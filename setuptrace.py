"""SetupTrace: an elapsed-time view of installer activity on Windows."""
from pathlib import Path
from datetime import datetime
import queue
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from events import Event, LIMIT, changed_locations, export_csv, import_procmon, is_change
from wintrace import command_for, trace
from i18n import LANGUAGES, detail_for, translate

BG, PANEL, INK, MUTED, ACCENT = "#10151e", "#1b2431", "#e8eef6", "#aabacf", "#7cf1cc"
def self_command(flag):
    if getattr(sys, "frozen", False):
        return [sys.executable, flag]
    return [sys.executable, str(Path(__file__).resolve()), flag]


def demo_worker():
    path = Path("example.txt")
    time.sleep(.25)
    path.write_text("Demo file created by SetupTrace", encoding="utf-8")
    subprocess.run(self_command("--demo-child"), check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    time.sleep(.25)
    path.rename("example-renamed.txt")



class App:
    def __init__(self, root):
        self.root = root
        root.geometry("1100x650")
        root.minsize(850, 450)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.stop = None
        self.worker = None
        self.inbox = queue.Queue(maxsize=24000)
        self.rows = []
        self.dropped = False
        self.zero = None
        self.target = tk.StringVar()
        self.folder = tk.StringVar()
        self.query = tk.StringVar()
        self.lang = "ru"
        self.language_label = tk.StringVar(value=LANGUAGES[self.lang])
        self.locations_popup = None
        self.status = tk.StringVar()
        self.set_status("ready")
        self.clock = tk.StringVar(value="--:--:--")
        self.changes_only = tk.BooleanVar()
        self._theme()
        self._layout()
        self.query.trace_add("write", lambda *_: self.redraw())
        root.after(60, self.pump)

    def t(self, key, **params):
        return translate(self.lang, key, **params)

    def set_status(self, key, **params):
        self.status_message = (key, params)
        self.status.set(self.t(key, **params))

    def select_language(self, _event=None):
        lang = next((code for code, label in LANGUAGES.items() if label == self.language_label.get()), self.lang)
        self.set_language(lang)

    def set_language(self, lang):
        if lang == self.lang or lang not in LANGUAGES:
            return
        selection = self.table.selection()
        if self.locations_popup and self.locations_popup.winfo_exists():
            self.locations_popup.destroy()
        self.lang = lang
        self.language_label.set(LANGUAGES[lang])
        self.shell.destroy()
        self._layout()
        self.set_running(bool(self.worker))
        self.redraw()
        self.set_status(self.status_message[0], **self.status_message[1])
        if selection and self.table.exists(selection[0]):
            self.table.selection_set(selection[0])
            self.table.see(selection[0])
            self.selected(None)

    def _theme(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=INK, font=("Segoe UI", 10))
        style.configure("Title.TLabel", foreground=INK, font=("Segoe UI Semibold", 25))
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("Clock.TLabel", foreground=ACCENT, font=("Consolas", 19, "bold"))
        style.configure("TButton", background=PANEL, foreground=INK, padding=(10, 6), borderwidth=1)
        style.map("TButton", background=[("active", "#2b3e51")], foreground=[("disabled", "#64768a")])
        style.configure("TEntry", fieldbackground=PANEL, foreground=INK, insertcolor=INK, padding=5)
        style.configure("Treeview", background=PANEL, foreground=INK, fieldbackground=PANEL, rowheight=25,
                        font=("Segoe UI", 10), borderwidth=0)
        style.configure("Treeview.Heading", background="#29384b", foreground=INK, relief="flat")
        style.map("Treeview", background=[("selected", "#24536a")])

    def _layout(self):
        self.root.title(f"SetupTrace — {self.t('title')}")
        shell = self.shell = ttk.Frame(self.root, padding=18)
        shell.pack(fill="both", expand=True)
        title = ttk.Frame(shell)
        title.pack(fill="x")
        ttk.Label(title, text="SetupTrace", style="Title.TLabel").pack(side="left")
        ttk.Label(title, textvariable=self.clock, style="Clock.TLabel").pack(side="right")
        menu = ttk.Combobox(title, state="readonly", textvariable=self.language_label, values=tuple(LANGUAGES.values()), width=11)
        menu.pack(side="right", padx=(5, 17))
        menu.bind("<<ComboboxSelected>>", self.select_language)
        ttk.Label(title, text=self.t("language"), style="Muted.TLabel").pack(side="right")
        ttk.Label(shell, text=self.t("subtitle"), style="Muted.TLabel").pack(anchor="w", pady=(0, 11))
        for label, variable, browse in (("installer", self.target, self.browse_target), ("folder", self.folder, self.browse_folder)):
            bar = ttk.Frame(shell)
            bar.pack(fill="x", pady=(0, 5))
            ttk.Label(bar, text=self.t(label), width=20).pack(side="left")
            ttk.Entry(bar, textvariable=variable).pack(side="left", fill="x", expand=True, padx=(0, 7))
            ttk.Button(bar, text=self.t("browse"), command=browse).pack(side="right")
        controls = ttk.Frame(shell)
        controls.pack(fill="x", pady=(5, 8))
        self.start_btn = ttk.Button(controls, text=self.t("launch"), command=self.start)
        self.stop_btn = ttk.Button(controls, text=self.t("stop"), command=self.end, state="disabled")
        self.demo_btn = ttk.Button(controls, text=self.t("demo"), command=self.demo)
        self.import_btn = ttk.Button(controls, text=self.t("import"), command=self.load)
        self.export_btn = ttk.Button(controls, text=self.t("export"), command=self.save)
        for button in (self.start_btn, self.stop_btn, self.demo_btn, self.import_btn, self.export_btn):
            button.pack(side="left", padx=(0, 6))
        ttk.Button(controls, text=self.t("locations"), command=self.locations).pack(side="left", padx=(0, 6))
        ttk.Entry(controls, textvariable=self.query, width=15).pack(side="right")
        ttk.Label(controls, text=self.t("search") + " ", style="Muted.TLabel").pack(side="right")
        ttk.Checkbutton(shell, text=self.t("changes"), variable=self.changes_only, command=self.redraw).pack(anchor="w", pady=(0, 5))
        frame = ttk.Frame(shell)
        frame.pack(fill="both", expand=True)
        cols = ("time", "source", "pid", "event", "target", "result")
        self.table = ttk.Treeview(frame, columns=cols, show="headings", selectmode="browse")
        for col, name, width in zip(cols, ("time", "source", "PID", "operation", "object", "result"), (82, 150, 58, 145, 350, 100)):
            self.table.heading(col, text=self.t(name))
            self.table.column(col, width=width, minwidth=45, stretch=col in ("target",))
        scroll = ttk.Scrollbar(frame, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(side="left", fill="both", expand=True)
        self.table.tag_configure("notice", foreground="#ffd484")
        self.table.tag_configure("process", foreground=ACCENT)
        self.table.bind("<<TreeviewSelect>>", self.selected)
        self.detail = tk.Text(shell, height=4, wrap="word", bg=PANEL, fg=INK, padx=8, pady=5, relief="flat")
        self.detail.pack(fill="x", pady=(8, 0))
        self.show_detail(self.t("pick_event"))
        ttk.Label(shell, textvariable=self.status, style="Muted.TLabel", wraplength=800).pack(anchor="w", pady=(3, 0))

    def browse_target(self):
        path = filedialog.askopenfilename(filetypes=[(self.t("windows_files"), "*.exe *.msi"), (self.t("all_files"), "*")])
        if path:
            self.target.set(path)
            if not self.folder.get():
                self.folder.set(str(Path(path).parent))

    def browse_folder(self):
        path = filedialog.askdirectory()
        if path:
            self.folder.set(path)

    def start(self):
        try:
            path = Path(self.target.get()).expanduser().resolve()
            folder = Path(self.folder.get()).expanduser().resolve() if self.folder.get() else path.parent
            if path.suffix.casefold() not in (".exe", ".msi"):
                raise ValueError(self.t("bad_type"))
            command = command_for(path)
            if not path.is_file() or not folder.is_dir():
                raise ValueError(self.t("bad_path"))
        except (OSError, ValueError) as exc:
            messagebox.showerror(self.t("cannot_start"), str(exc))
            return
        if messagebox.askokcancel(self.t("confirm_title"), f"{path}\n\n{self.t('confirm')}", icon="warning"):
            self.begin(command, path.parent, folder)

    def demo(self):
        def work(stop, emit):
            with tempfile.TemporaryDirectory(prefix="setuptrace-demo-") as path:
                trace(self_command("--demo-worker"), path, path, stop, emit, creationflags=subprocess.CREATE_NO_WINDOW)

        self.begin_worker(work, "demo_status")

    def begin(self, command, directory, folder):
        self.begin_worker(lambda stop, emit: trace(command, directory, folder, stop, emit),
                          "watching", folder=folder)

    def begin_worker(self, callback, status, **params):
        if self.worker:
            return
        self.rows.clear()
        self.query.set("")
        self.redraw()
        self.set_status(status, **params)
        self.show_detail(self.t("pick_event"))
        self.dropped = False
        self.zero = time.monotonic()
        self.stop = threading.Event()
        stop, zero, inbox = self.stop, self.zero, self.inbox
        wall_zero = time.time()

        def emit(source, pid, operation, path, detail, when=None):
            sec = (time.monotonic() if when is None else when) - zero
            try:
                stamp = datetime.fromtimestamp(wall_zero + sec).strftime("%H:%M:%S")
                inbox.put_nowait(Event(sec, source, pid, operation, path, detail, stamp, live=True))
            except queue.Full:
                self.dropped = True

        def run():
            try:
                callback(stop, emit)
            except (OSError, ValueError) as exc:
                emit("Notice", "", "Trace error", "", str(exc))

        self.worker = threading.Thread(target=run, daemon=True)
        self.worker.start()
        self.set_running(True)

    def set_running(self, running):
        for button in (self.start_btn, self.demo_btn, self.import_btn):
            button.state(["disabled" if running else "!disabled"])
        self.stop_btn.state(["!disabled" if running else "disabled"])

    def end(self):
        if self.worker and self.stop:
            self.stop.set()
            self.set_status("stopping")

    def close(self):
        self.end()
        self.root.destroy()

    def pump(self):
        if self.worker:
            for _ in range(350):
                try:
                    row = self.inbox.get_nowait()
                except queue.Empty:
                    break
                if len(self.rows) >= LIMIT:
                    self.dropped = True
                    continue
                self.rows.append(row)
                self.insert(len(self.rows) - 1, row)
            if not self.worker.is_alive() and self.inbox.empty():
                self.worker = None
                self.set_running(False)
                self.rows.sort(key=lambda item: item.seconds)
                self.redraw()
                self.set_status("ended_clipped" if self.dropped else "ended", count=len(self.rows))
                self.clock.set(self.rows[-1].timestamp if self.rows else "--:--:--")
            else:
                self.clock.set(datetime.now().strftime("%H:%M:%S"))
        self.root.after(60, self.pump)

    def insert(self, i, row):
        if self.changes_only.get() and not is_change(row):
            return
        q = self.query.get().casefold().strip()
        source, operation, detail = self.display_fields(row)
        if q and not any(q in col.casefold() for col in (row.pid, row.source, row.operation, row.path, row.detail, source, operation, detail)):
            return
        self.table.insert("", "end", iid=str(i), values=(row.timestamp, source, row.pid, operation, row.path, row.result), tags=(row.source.casefold(),))

    def display_fields(self, row):
        if row.live:
            return self.t(row.source), self.t(row.operation), detail_for(self.lang, row.detail)
        return row.source, row.operation, row.detail

    def redraw(self):
        self.table.delete(*self.table.get_children())
        for i, row in enumerate(self.rows):
            self.insert(i, row)

    def selected(self, _event):
        selection = self.table.selection()
        if selection:
            row = self.rows[int(selection[0])]
            source, operation, detail = self.display_fields(row)
            self.show_detail(f"{row.timestamp}   |   {operation}   |   {source}   |   PID {row.pid}\n{row.path}\n{detail}")

    def show_detail(self, text):
        self.detail.config(state="normal")
        self.detail.delete("1.0", "end")
        self.detail.insert("1.0", text)
        self.detail.config(state="disabled")

    def locations(self):
        locations = changed_locations(self.rows)
        if self.locations_popup and self.locations_popup.winfo_exists():
            self.locations_popup.lift()
            return
        popup = self.locations_popup = tk.Toplevel(self.root)
        popup.title(self.t("locations_title"))
        popup.geometry("880x480")
        popup.configure(bg=BG)
        ttk.Label(popup, text=self.t("locations_hint"), padding=10).pack(anchor="w")
        box = ttk.Frame(popup, padding=(10, 0, 10, 10))
        box.pack(fill="both", expand=True)
        tree = ttk.Treeview(box, columns=("type", "path", "count", "time"), show="headings")
        for col, name, width in (("type", "type", 105), ("path", "path", 500), ("count", "event_count", 90), ("time", "first", 90)):
            tree.heading(col, text=self.t(name))
            tree.column(col, width=width, stretch=col == "path")
        scroll = ttk.Scrollbar(box, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        tree.pack(side="left", fill="both", expand=True)
        paths = {}
        for (kind, path), rows in sorted(locations.items(), key=lambda item: (-len(item[1]), item[0])):
            first = min(rows, key=lambda row: row.seconds)
            item = tree.insert("", "end", values=(self.t(kind), path, len(rows), first.timestamp))
            paths[item] = path

        def select(_):
            if tree.selection():
                self.query.set(paths[tree.selection()[0]])
                popup.destroy()

        tree.bind("<Double-1>", select)

    def load(self):
        path = filedialog.askopenfilename(filetypes=[(self.t("csv_files"), "*.csv")])
        if path:
            try:
                self.rows, clipped = import_procmon(path)
            except (OSError, ValueError) as exc:
                messagebox.showerror(self.t("import_error"), self.t("invalid_csv") if isinstance(exc, ValueError) else str(exc))
                return
            self.query.set("")
            self.redraw()
            self.clock.set(self.rows[-1].timestamp if self.rows else "--:--:--")
            self.set_status("imported_clipped" if clipped else "imported", count=len(self.rows))

    def save(self):
        if not self.rows:
            messagebox.showinfo(self.t("empty_export"), self.t("empty_export_hint"))
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[(self.t("csv_files"), "*.csv")])
        if path:
            try:
                export_csv(path, sorted(self.rows, key=lambda row: row.seconds))
                self.set_status("exported", count=len(self.rows), path=path)
            except OSError as exc:
                messagebox.showerror(self.t("export_error"), str(exc))


def main():
    if sys.argv[1:] == ["--demo-child"]:
        time.sleep(.7)
        return 0
    if sys.argv[1:] == ["--demo-worker"]:
        demo_worker()
        return 0
    root = tk.Tk()
    if sys.argv[1:] == ["--smoke-test"]:
        root.withdraw()
        app = App(root)
        app.set_language("kk")
        app.demo()
        deadline = time.monotonic() + 18
        def finish():
            if app.worker and time.monotonic() < deadline:
                root.after(80, finish)
            else:
                root.quit()
        root.after(80, finish)
        root.mainloop()
        required = {"Started", "Child observed", "Created", "Renamed to"}
        passed = app.worker is None and required <= {row.operation for row in app.rows}
        root.destroy()
        return 0 if passed else 1
    App(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
