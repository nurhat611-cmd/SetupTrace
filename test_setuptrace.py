import csv
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
import unittest

from events import Event, changed_locations, clock_seconds, export_csv, import_procmon, is_change
from wintrace import command_for, decode_changes, trace


class SetupTraceTests(unittest.TestCase):
    def test_time_and_midnight(self):
        self.assertEqual(clock_seconds("12:00:00 AM"), 0.)
        self.assertAlmostEqual(clock_seconds("9:09:50.2500000 PM"), 21 * 3600 + 9 * 60 + 50.25)
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "trace.csv"
            with path.open("w", encoding="utf-16", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(["Time of Day", "Process Name", "PID", "Operation", "Path", "Result", "Detail"])
                writer.writerow(["11:59:59.75 PM", "setup.exe", "3", "WriteFile", r"C:\Apps\x.txt", "SUCCESS", "Length: 19"])
                writer.writerow(["12:00:00.25 AM", "setup.exe", "3", "RegSetValue", r"HKCU\Software\Demo\Key", "SUCCESS", "Type: REG_SZ, Data: Test"])
            rows, clipped = import_procmon(path)
            self.assertFalse(clipped)
            self.assertEqual([e.timestamp for e in rows], ["23:59:59", "00:00:00"])
            self.assertAlmostEqual(rows[1].seconds, .5)
            self.assertIn("Data: Test", rows[1].detail)
            self.assertSetEqual(set(changed_locations(rows)), {("Folder", r"C:\Apps"), ("Registry", r"HKCU\Software\Demo")})

    def test_successful_changes_only(self):
        self.assertFalse(is_change(Event(0., "setup", "1", "WriteFile", "x", "", result="ACCESS DENIED")))
        self.assertFalse(is_change(Event(0., "setup", "1", "CreateFile", "x", "OpenResult: Opened", result="SUCCESS")))
        self.assertTrue(is_change(Event(0., "setup", "1", "CreateFile", "x", "OpenResult: Created", result="SUCCESS")))

    def test_file_events(self):
        name = "папка\\file.txt".encode("utf-16-le")
        self.assertEqual(list(decode_changes(struct.pack("<III", 0, 1, len(name)) + name)), [("Created", "папка\\file.txt")])
        self.assertEqual(list(decode_changes(struct.pack("<III", 0, 1, 200) + name)), [])

    def test_export_sanitizes_formulas(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "export.csv"
            export_csv(path, [Event(.25, "@name", "5", "WriteFile", "=FORMULA()", "sample", "21:09:50")])
            with path.open(encoding="utf-8-sig", newline="") as f:
                row = next(csv.DictReader(f))
            self.assertEqual(row["Time"], "21:09:50")
            self.assertEqual(row["Path"], "'=FORMULA()")

    def test_no_command_shell(self):
        path = Path(r"C:\Apps\setup & test.msi")
        command = command_for(path)
        self.assertTrue(command[0].lower().endswith("msiexec.exe"))
        self.assertEqual(command[1:], ["/i", str(path)])
        with self.assertRaises(ValueError):
            command_for(Path("setup.bat"))

    def test_live_process_and_folder_capture(self):
        import setuptrace
        rows = []
        with tempfile.TemporaryDirectory() as d:
            stop = threading.Event()
            trace(setuptrace.self_command("--demo-worker"), d, d, stop, lambda *row: rows.append(row))
        actions = {row[2] for row in rows}
        self.assertTrue({"Started", "Child observed", "Exited", "Created", "Renamed to"}.issubset(actions), rows)
        self.assertTrue(any(row[0] == "Folder" and row[1] == "—" for row in rows), rows)

    def test_gui_demo(self):
        import tkinter as tk
        from setuptrace import App
        root = tk.Tk()
        root.withdraw()
        app = App(root)
        app.demo()
        self.assertTrue(app.start_btn.instate(["disabled"]))
        app.language_label.set("Қазақша")
        app.select_language()
        self.assertEqual(app.lang, "kk")
        self.assertEqual(app.table.heading("time", "text"), "Уақыт")
        self.assertTrue(app.start_btn.instate(["disabled"]))
        def check():
            if app.worker is None:
                root.quit()
            else:
                root.after(50, check)
        root.after(25, check)
        root.after(8500, root.quit)
        try:
            root.mainloop()
            self.assertIsNone(app.worker)
            self.assertTrue(app.rows)
            self.assertRegex(app.rows[0].timestamp, r"^\d\d:\d\d:\d\d$")
            count = len(app.rows)
            self.assertIn("Бақылау аяқталды", app.status.get())
            self.assertTrue(any("Жасалды" in app.table.item(child, "values") for child in app.table.get_children()))
            app.locations()
            self.assertEqual(app.locations_popup.title(), "Өзгерген қалталар мен тізілім кілттері")
            app.set_language("en")
            self.assertEqual(app.table.heading("time", "text"), "Time")
            self.assertIn("Trace ended", app.status.get())
            self.assertEqual(len(app.rows), count)
            self.assertTrue(app.start_btn.instate(["!disabled"]))
            app.set_language("ru")
            self.assertEqual(app.table.heading("time", "text"), "Время")
            app.query.set("создано")
            self.assertTrue(app.table.get_children())
            row = Event(0, "setup.exe", "42", "RegSetValue", "HKCU", "Data: 1", "21:09:50", "SUCCESS")
            self.assertEqual(app.display_fields(row), ("setup.exe", "RegSetValue", "Data: 1"))
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
