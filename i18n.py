"""Interface strings. Procmon fields and Windows error text are intentionally preserved."""
LANGUAGES = {"en": "English", "kk": "Қазақша", "ru": "Русский"}

# English, Kazakh, Russian.
STRINGS = {
    "title": ("Installer activity log", "Орнатушы әрекеттерінің журналы", "Журнал действий установщика"),
    "subtitle": ("WINDOWS / ACTIVITY TIMELINE", "WINDOWS / ӘРЕКЕТТЕР УАҚЫТЫ", "WINDOWS / ЖУРНАЛ ДЕЙСТВИЙ ПО ВРЕМЕНИ"),
    "language": ("Language", "Тіл", "Язык"),
    "installer": ("Installer", "Орнатушы", "Установщик"),
    "folder": ("Watch folder", "Бақыланатын қалта", "Папка наблюдения"),
    "browse": ("Browse…", "Таңдау…", "Выбрать…"),
    "launch": ("Launch", "Іске қосу", "Запустить"),
    "stop": ("Stop", "Тоқтату", "Стоп"),
    "demo": ("Demo", "Демо", "Демо"),
    "import": ("Import Procmon", "Procmon импорттау", "Импорт Procmon"),
    "export": ("Export CSV", "CSV экспорттау", "Экспорт CSV"),
    "locations": ("Folders and keys", "Қалталар мен кілттер", "Папки и ключи"),
    "search": ("Search", "Іздеу", "Поиск"),
    "changes": ("Changes only", "Тек өзгерістер", "Только изменения"),
    "time": ("Time", "Уақыт", "Время"),
    "source": ("Source / process", "Дереккөз / процесс", "Источник / процесс"),
    "operation": ("Operation", "Әрекет", "Действие"),
    "object": ("Full path / object", "Толық жол / нысан", "Полный путь / объект"),
    "result": ("Result", "Нәтиже", "Результат"),
    "ready": ("Ready. Demo shows a trace without running an installer.", "Дайын. Демо орнатушыны іске қоспай, журналды көрсетеді.", "Готово. «Демо» покажет журнал без запуска установщика."),
    "pick_event": ("Select an event to see its full path and details.", "Толық жол мен мәліметтерді көру үшін оқиғаны таңдаңыз.", "Выбери строку, чтобы увидеть полный путь и детали операции."),
    "windows_files": ("Windows programs", "Windows бағдарламалары", "Программы Windows"),
    "all_files": ("All files", "Барлық файлдар", "Все файлы"),
    "csv_files": ("CSV files", "CSV файлдары", "Файлы CSV"),
    "bad_type": ("Select a Windows .exe or .msi file.", "Windows жүйесіне арналған .exe немесе .msi файлын таңдаңыз.", "Выбери файл Windows с расширением .exe или .msi."),
    "bad_path": ("Select an existing installer and watch folder.", "Бар орнатушыны және бақыланатын қалтаны таңдаңыз.", "Выбери существующий установщик и папку наблюдения."),
    "cannot_start": ("Cannot start", "Іске қосу мүмкін емес", "Не удалось запустить"),
    "confirm_title": ("Launch installer?", "Орнатушы іске қосылсын ба?", "Запустить установщик?"),
    "confirm": ("SetupTrace does not isolate installers or undo changes. Only launch files you trust.", "SetupTrace орнатушыны оқшауламайды және өзгерістерді кері қайтармайды. Тек сенімді файлдарды іске қосыңыз.", "SetupTrace не изолирует установщик и не отменяет изменения. Запускай только файлы, которым доверяешь."),
    "demo_status": ("Demo uses a temporary folder. No installer is running.", "Демо уақытша қалтаны пайдаланады. Орнатушы іске қосылмайды.", "Демо использует временную папку. Установщик не запускается."),
    "watching": ("Watching {folder}. Folder events have no process ID.", "Бақылауда: {folder}. Қалта оқиғаларында процесс идентификаторы жоқ.", "Наблюдение: {folder}. У событий папки нет PID."),
    "stopping": ("Stopping observation; the installer is not terminated.", "Бақылау тоқтатылуда. Орнатушы жұмысын жалғастырады.", "Наблюдение останавливается. Установщик продолжает работать."),
    "ended": ("Trace ended. Events: {count}.", "Бақылау аяқталды. Оқиғалар саны: {count}.", "Наблюдение завершено. Событий: {count}."),
    "ended_clipped": ("Trace ended. Events: {count}. Some events were dropped.", "Бақылау аяқталды. Оқиғалар саны: {count}. Кейбір оқиғалар сақталмады.", "Наблюдение завершено. Событий: {count}. Некоторые события пропущены."),
    "locations_title": ("Changed folders and registry keys", "Өзгерген қалталар мен тізілім кілттері", "Затронутые папки и ключи"),
    "locations_hint": ("Recorded changes only. Double-click a path to filter the log.", "Тек тіркелген өзгерістер. Журналды сүзу үшін жолды екі рет басыңыз.", "Только наблюдавшиеся изменения. Двойной клик — фильтр журнала."),
    "type": ("Type", "Түрі", "Тип"),
    "path": ("Full path", "Толық жол", "Полный путь"),
    "event_count": ("Events", "Оқиғалар", "Событий"),
    "first": ("First seen", "Алғашқысы", "Первое"),
    "import_error": ("Import failed", "Импорттау сәтсіз аяқталды", "Не удалось импортировать"),
    "imported": ("Procmon CSV · Events: {count} · Original log time", "Procmon CSV · Оқиғалар саны: {count} · Журналдағы уақыт", "Procmon CSV · Событий: {count} · Время из журнала"),
    "imported_clipped": ("Procmon CSV · Events: {count} · Import limit reached", "Procmon CSV · Оқиғалар саны: {count} · Импорт шегіне жетті", "Procmon CSV · Событий: {count} · Достигнут лимит импорта"),
    "empty_export": ("Nothing to export", "Экспорттайтын дерек жоқ", "Нечего экспортировать"),
    "empty_export_hint": ("Capture or import some events first.", "Алдымен оқиғаларды тіркеңіз немесе импорттаңыз.", "Сначала запиши или импортируй события."),
    "exported": ("Exported {count} events to {path}.", "{count} оқиға мына файлға экспортталды: {path}.", "Событий экспортировано: {count}. Файл: {path}."),
    "export_error": ("Export failed", "Экспорттау сәтсіз аяқталды", "Не удалось экспортировать"),
    "invalid_csv": ("Expected Procmon CSV with English column headings.", "Баған атаулары ағылшынша жазылған Procmon CSV файлы қажет.", "Нужен CSV из Procmon с английскими заголовками столбцов."),
    "Folder": ("Folder", "Қалта", "Папка"),
    "Registry": ("Registry", "Тізілім", "Реестр"),
    "Process": ("Process", "Процесс", "Процесс"),
    "Notice": ("Notice", "Ескерту", "Сообщение"),
    "Created": ("Created", "Жасалды", "Создано"),
    "Deleted": ("Deleted", "Жойылды", "Удалено"),
    "Changed": ("Changed", "Өзгерді", "Изменено"),
    "Renamed from": ("Renamed from", "Бұрынғы атауы", "Переименовано: старое имя"),
    "Renamed to": ("Renamed to", "Жаңа атауы", "Переименовано: новое имя"),
    "Process not attributed": ("Process not attributed", "Процесс анықталмады", "Процесс не определён"),
    "Started": ("Started", "Іске қосылды", "Запущено"),
    "Child observed": ("Child process observed", "Еншілес процесс байқалды", "Обнаружен дочерний процесс"),
    "Exited": ("Exited", "Аяқталды", "Завершилось"),
    "Folder unavailable": ("Folder unavailable", "Қалта қолжетімсіз", "Папка недоступна"),
    "Watcher failed": ("Watcher failed", "Бақылауды бастау мүмкін болмады", "Не удалось начать наблюдение"),
    "Folder events lost": ("Folder events lost", "Қалта оқиғалары жоғалды", "События папки потеряны"),
    "Watcher error": ("Watcher error", "Бақылау қатесі", "Ошибка наблюдения"),
    "Could not trace": ("Could not trace", "Бақылау мүмкін болмады", "Не удалось отследить"),
    "Trace error": ("Trace error", "Бақылау қатесі", "Ошибка журнала"),
    "Watcher buffer overflowed": ("Watcher buffer overflowed", "Бақылау буфері толып кетті", "Буфер наблюдения переполнен"),
    "Watcher could not read a batch": ("Watcher could not read a batch", "Оқиғалар тобы оқылмады", "Не удалось прочитать очередную группу событий"),
    "No longer in snapshot": ("No longer in snapshot", "Енді процестер тізімінде жоқ", "Больше нет в списке процессов"),
    "launched_user": ("Launched with current user permissions", "Ағымдағы пайдаланушының құқықтарымен іске қосылды", "Запущено с правами текущего пользователя"),
    "image_detail": ("Image: {path}", "Бағдарлама файлы: {path}", "Файл программы: {path}"),
    "parent_pid": ("Parent PID {pid}", "Ата-ана процесінің PID: {pid}", "PID родительского процесса: {pid}"),
    "exit_code": ("Exit code {code}", "Аяқталу коды: {code}", "Код завершения: {code}"),
}


def translate(lang, key, **params):
    if key not in STRINGS:
        return key
    return STRINGS[key][tuple(LANGUAGES).index(lang)].format(**params)


def detail_for(lang, detail):
    parts = []
    for part in detail.split(" | "):
        if part.startswith("Image: "):
            part = translate(lang, "image_detail", path=part[7:])
        elif part.startswith("Parent PID "):
            part = translate(lang, "parent_pid", pid=part[11:])
        elif part.startswith("Exit code "):
            part = translate(lang, "exit_code", code=part[10:])
        elif part == "Launched with current user permissions":
            part = translate(lang, "launched_user")
        elif part in {"Process not attributed", "Watcher buffer overflowed", "Watcher could not read a batch", "No longer in snapshot"}:
            part = translate(lang, part)
        parts.append(part)
    return " | ".join(parts)
