import os
import zipfile
from datetime import datetime
import time
import json
from rich.tree import Tree
from rich import print as rprint
from rich.console import Console, ConsoleOptions
from rich import print
from rich.panel import Panel
from rich import style

BACKUP_DIR = "backups"
LOG_DIR = "logs"
os.makedirs(LOG_DIR, exist_ok=True)

LOG_FILE = os.path.join(
    LOG_DIR,
    f"log_{datetime.now().strftime('%Y-%m-%d')}.txt"
)
def log(msg):
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}\n")

def get_source_dir():
    path = input("Введите путь к папке для бэкапа: ").strip()
    return path

def ensure_free_space(required_space):
    # + запас (например 100MB)
    required_space = total_size + 100 * 1024 * 1024
    if not ensure_free_space(required_space):
        return
    os.makedirs(BACKUP_DIR, exist_ok=True)
    while True:
        free_space = shutil.disk_usage(BACKUP_DIR).free
        if free_space >= required_space:
            return True
        # получаем список бэкапов (старые → новые)
        backups = [
            os.path.join(BACKUP_DIR, f)
            for f in os.listdir(BACKUP_DIR)
            if f.endswith(".zip")
        ]
        if not backups:
            print("[red]Недостаточно места и нечего удалять![/red]")
            return False
        backups.sort(key=lambda x: os.path.getmtime(x))  # самый старый первый
        oldest = backups[0]
        try:
            os.remove(oldest)
            # удаляем метаданные тоже
            meta = oldest + ".json"
            if os.path.exists(meta):
                os.remove(meta)
            print(f"[yellow]Удалён старый бэкап:[/yellow] {os.path.basename(oldest)}")
            log(f"INFO: Auto-deleted backup: {oldest}")
        except Exception as e:
            print(f"[red]Ошибка удаления:[/red] {oldest}")
            log(f"ERROR: Failed to delete backup: {oldest} | {e}")
            return False

# -------------------------
# 📦 СОЗДАНИЕ БЭКАПА
# -------------------------
def create_backup(source_dir):
    log(f"START backup: {source_dir}")
    if not os.path.exists(source_dir):
        print("[red]Папка не найдена[/red]")
        log("ERROR: source folder not found")
        time.sleep(1)
        os.system("cls")
        return
    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_name = f"backup_{timestamp}.zip"
    backup_path = os.path.join(BACKUP_DIR, backup_name)
    meta = {
        "source_dir": source_dir,
        "created": datetime.now().isoformat(),
        "backup_file": backup_name
    }
    with open(backup_path + ".json", "w") as f:
        json.dump(meta, f)

    # 📦 архив
    with zipfile.ZipFile(backup_path, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(source_dir):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, source_dir)
                zipf.write(file_path, arcname)

    print(f"[green]Бэкап создан: [/green]{backup_path}")
    log(f"BACKUP created: {backup_path}")
    time.sleep(3)
    os.system("cls")

# -------------------------
# 📋 СПИСОК БЭКАПОВ
# -------------------------
def list_backups():
    if not os.path.exists(BACKUP_DIR):
        print("[red]Папка backups не найдена[/red]")
        log("ERROR: folder 'backups' not found!")
        time.sleep(3)
        os.system("cls")
        return []
    files = [f for f in os.listdir(BACKUP_DIR) if f.endswith(".zip")]
    if not files:
        print("[yellow]Бэкапы отсутствуют![/yellow]")
        log("WARNING: backups is not found")
        time.sleep(3)
        os.system("cls")
        return []
    files.sort(key=lambda x: os.path.getmtime(os.path.join(BACKUP_DIR, x)), reverse=True)
    print("\n Доступные бэкапы:\n")
    paths = []
    for i, file in enumerate(files, 1):
        path = os.path.join(BACKUP_DIR, file)
        size = os.path.getsize(path) / 1024
        print(f"{i}. {file} ({size:.2f} KB)")
        paths.append(path)
    os.system("pause")
    os.system("cls")
    return paths


# -------------------------
# 🔍 ПРОВЕРКА ЦЕЛОСТНОСТИ
# -------------------------
def check_backups():
    os.system("cls")
    backups = list_backups()
    for backup in backups:
        try:
            with zipfile.ZipFile(backup, "r") as zipf:
                bad_file = zipf.testzip()
                if bad_file:
                    print(f"[red]Повреждён файл: [/red]{bad_file} в {backup}")
                    log("WARNING: File Damage (The file is corrupted) ")
                else:
                    time.sleep(2)
                    print(f"[green]Архив цел: [/green]{os.path.basename(backup)}")
                    log("INFO: The ARCHIVE is INTACT ")
                    os.system("pause")
                    os.system("cls")
        except zipfile.BadZipFile:
            time.sleep(2)
            print(f"[yellow]Битый архив:[/yellow] {backup}")
            log("WARNING: Arhive Damage (The ARCHIVE is corrupted) ")
            time.sleep(2)
            os.system("pause")
            os.system("cls")
    backups = 0

# -----------------------------------
# ♻️ ВОССТАНОВЛЕНИЕ (последний бэкап)
# -----------------------------------
def restore_latest():
    backups = list_backups()
    if not backups:
        return
    latest_backup = backups[0]
    meta_file = latest_backup + ".json"
    log(f"INFO: RESTORE started - {latest_backup}")
    if not os.path.exists(meta_file):
        print("[red]Нет метаданных, восстановление невозможно[/red]")
        log("ERROR: metadata is not found, recovery impossible! ")
        time.sleep(2)
        os.system("cls")
        return
    with open(meta_file, "r") as f:
        meta = json.load(f)
    target_dir = meta["source_dir"]
    log(f"INFO: RESTORE target - {target_dir}")
    print(f"[ ]Восстановление в оригинальную папку: {target_dir}")
    time.sleep(2)
    with zipfile.ZipFile(latest_backup, "r") as zipf:
        zipf.extractall(target_dir)
    print(f"[[green]+[/green]]Восстановлено в оригинальную папку: {target_dir}")
    log("INFO: RESTORE completed successfully")
    time.sleep(2)
    os.system(f'start scripts\\scriptrestore.bat "{target_dir}"')
    log("INFO: 'scriptrestore.bat' was run")
    time.sleep(2)
    print("Скопировано в ...\\restored\\")
    log("INFO: Recovered files was copyed to folder - ...\\restored\\")
    time.sleep(3)
    os.system("cls")
    if os.path.exists(target_dir):
        os.startfile(target_dir)
    os.system("pause")
    os.system("cls")

# -------------------------
# 🗑 УДАЛЕНИЕ БЭКАПА
# -------------------------
def delete_backup():
    backups = list_backups()
    if not backups:
        return
    try:
        choice = int(input("Введите номер бэкапа для удаления: "))
        selected = backups[choice - 1]
        os.remove(selected)
        print(f"Удалён: [red]{os.path.basename(selected)}[/red]")
    except:
        print("[red]Ошибка удаления[/red]")
        log("ERROR: Error of deleting! MODULE: delete_backup()")
    time.sleep(2)
    os.system("cls")

# -------------------------
# 🔁 ЗАМЕНА БЭКАПА
# -------------------------
def replace_backup():
    backups = list_backups()
    if len(backups) < 2:
        os.system("cls")
        print("[yellow]Недостаточно бэкапов для замены[/yellow]")
        time.sleep(2)
        os.system("cls")
        return
    try:
        src = int(input("Номер бэкапа ИСТОЧНИКА: "))
        dst = int(input("Номер бэкапа, который ЗАМЕНИТЬ: "))
        src_path = backups[src - 1]
        dst_path = backups[dst - 1]
        with open(src_path, "rb") as f_src:
            with open(dst_path, "wb") as f_dst:
                f_dst.write(f_src.read())
        print(f"{os.path.basename(dst_path)} [yellow]заменён содержимым[/yellow] {os.path.basename(src_path)}")
    except:
        print("[red]Ошибка замены[/red]")
        log("ERROR: Error of replacing! MODULE: replace_backup()")
    time.sleep(2)
    os.system("cls")

# ---------------------------
# 🗑♻️УДАЛЕНИЕ ВОССТАНОВЛЕННЫХ ДАННЫХ ИХ БЭКАПОВ (ПАПКА ...restored\)
# ---------------------------
def delete_restored_files():
    os.system("cls")
    print("[yellow]Запуск скрипта...[/yellow]")
    time.sleep(3)
    os.system("start scripts\\scriptrestoredelete.bat")
    log("INFO: 'scriptrestoredelete.bat' was run")
    time.sleep(3)
    os.system("cls")

# -------------------------
# 📋♻️ СПИСОК ВОССТАНОВЛЕННЫХ ДАННЫХ/ФАЙЛОВ ИХ БЭКАПОВ
# -------------------------
def list_restored_files():
    os.system("cls")
    print("[yellow]Запуск скрипта...[/yellow]")
    time.sleep(3)
    os.system("start scripts\\scriptrestorelist.bat")
    log("INFO: 'scriptrestorelist.bat' was run")
    time.sleep(3)
    os.system("cls")
# -------------------------
# 📅 СРАВНЕНИЕ ПО ДАТЕ (СТАРЫЕ → НОВЫЕ)
# -------------------------
def compare_backups_by_date_from_old_to_new():
    if not os.path.exists(BACKUP_DIR):
        print("[red]Нет папки backups![/red]")
        log("ERROR: folder 'backups' not found!")
        return
    files = [f for f in os.listdir(BACKUP_DIR) if f.endswith(".zip")]
    if not files:
        print("[yellow]Нет бэкапов[/yellow]")
        log("WARNING: backups is not found")
        time.sleep(2)
        os.system("cls")
        return
    # сортировка от старых к новым
    files.sort(key=lambda x: os.path.getmtime(os.path.join(BACKUP_DIR, x)))
    print("\nБэкапы (от старых к новым):\n")
    for file in files:
        path = os.path.join(BACKUP_DIR, file)
        created_time = datetime.fromtimestamp(os.path.getmtime(path))
        print(f"{file} | {created_time}")
    input("\nНажмите Enter...")
    os.system("cls")

# -------------------------
# 📅 СРАВНЕНИЕ ПО ДАТЕ (НОВЫЕ → СТАРЫЕ)
# -------------------------
def compare_backups_by_date_from_new_to_old():
    if not os.path.exists(BACKUP_DIR):
        print("[red]Нет папки backups![/red]")
        log("ERROR: folder 'backups' not found!")
        return
    files = [f for f in os.listdir(BACKUP_DIR) if f.endswith(".zip")]
    if not files:
        print("[yellow]Нет бэкапов[/yellow]")
        log("WARNING: backups is not found")
        time.sleep(2)
        os.system("cls")
        return
    # сортировка от старых к новым
    files.sort(key=lambda x: os.path.getmtime(os.path.join(BACKUP_DIR, x)), reverse=True)
    print("\nБэкапы (от новых к к старым):\n")
    for file in files:
        path = os.path.join(BACKUP_DIR, file)
        created_time = datetime.fromtimestamp(os.path.getmtime(path))
        print(f"{file} | {created_time}")
    input("\nНажмите Enter...")
    os.system("cls")

# -------------------------
# 🧠 МЕНЮ
# -------------------------
def menu():
    while True:
        print("\n==============================")
        print("[green]СИСТЕМА РЕЗЕРВНОГО КОПИРОВАНИЯ[/green]")
        print("==============================")
        print("1. [yellow]Создать бэкап[/yellow]")
        print("2. [green]Показать бэкапы[/green]")
        print("3. [blue]Проверить бэкапы[/blue]")
        print("4. [red]Удалить бэкап[/red]")
        print("5. [yellow]Заменить бэкап[/yellow]")
        print("6. [cyan]Восстановить последний бэкап[/cyan]")
        print("7. [red]Удалить восстановленые данные из бэкапов[/red] (папка ..restored\\)")
        print("8. [green]Отобразить восстановленые данные из бэкапов[/green] (папка ..restored\\)")
        print("9. [green]Сравнить по дате[/green]")
        print("0. [white]Выход[/white]")
        choice = input("\nВыберите действие: ")
        if choice == "1":
            os.system("cls")
            src = get_source_dir()
            create_backup(src)
        elif choice == "2":
            os.system("cls")
            list_backups()
        elif choice == "3":
            check_backups()
        elif choice == "4":
            os.system("cls")
            delete_backup()
        elif choice == "5":
            os.system("cls")
            replace_backup()
        elif choice == "6":
            os.system("cls")
            restore_latest()
        elif choice == "7":
            os.system("cls")
            delete_restored_files()
        elif choice == "8":
            os.system("cls")
            list_restored_files()
        elif choice == "9":
            print("1. От старых к новым")
            print("2. От новых к старым")
            sort = input("Выбери сортировку(1-2): ")
            if sort == "1":
                compare_backups_by_date_from_old_to_new()
            elif sort == "2":
                compare_backups_by_date_from_new_to_old()
            else:
                print("[red]Нет выбранной сортировки, попробуйте ещё раз![/red]")
                time.sleep(3)
                os.system("cls")
                menu()
        elif choice == "0":
            os.system("cls")
            break
        else:
            print("[red]Неверный выбор![/red]")
            time.sleep(2)
            os.system("cls")

# -------------------------
# 🚀 ЗАПУСК
# -------------------------
if __name__ == "__main__":
    os.system("cls")
    os.system("title EazyReserve v2.0")
    menu()
