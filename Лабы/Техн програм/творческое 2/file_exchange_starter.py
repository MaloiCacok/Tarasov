from __future__ import annotations
import argparse
import csv
import fnmatch
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "workspace"
DATA = WORK / "data"
OUTBOX = WORK / "outbox"
INBOX = WORK / "inbox"


def prepare() -> None:
    for folder in (DATA, OUTBOX, INBOX, DATA / "nested"):
        folder.mkdir(parents=True, exist_ok=True)
    samples = {
        DATA / "notes.txt": "Заметка: основы файловой системы\nUTF-8: привет!\n",
        DATA / "log.txt": "2026-01-10;start\n2026-01-10;finish\n",
        DATA / "nested" / "task.txt": (
            "Задание для команды team_B от команды team_A\n\n"
            "1. Найдите все файлы *.txt в workspace/data и её подпапках.\n"
            "2. Вычислите контрольную сумму SHA-256 каждого файла.\n"
            "3. Создайте отчёт checksums.csv с относительными путями и контрольными суммами.\n"
            "4. Отправьте отчёт команде team_A в ZIP-пакете через файловую почту.\n"
        ),
    }
    for path, content in samples.items():
        if not path.exists():
            path.write_text(content, encoding="utf-8")
    bin_path = DATA / "sample.bin"
    if not bin_path.exists():
        bin_path.write_bytes(bytes([0, 1, 2, 254, 255]))
    print("Создана учебная структура:", WORK)


def scan_files(folder: Path, pattern: str = "*", min_size: int = 0) -> list[dict]: #TODO 1
    result = []
    for file in folder.rglob("*"):
        if not file.is_file():
            continue
        info = file.stat()
        if not fnmatch.fnmatch(file.name, pattern):
            continue
        if info.st_size < min_size:
            continue
        result.append({
            "name": file.name,
            "relative_path": str(file.relative_to(folder)),
            "size_bytes": info.st_size,
            "modified": datetime.fromtimestamp(info.st_mtime).isoformat(timespec="seconds"),
        })

    def sort_key(item):
        return item["name"], item["relative_path"]

    result.sort(key=sort_key)
    return result


def sha256_file(path: Path) -> str: #TODO 2
    hasher = hashlib.sha256()
    with path.open("rb") as file:
        while True:
            chunk = file.read(4096)
            if chunk == b"":
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def create_package(source: Path, sender: str, recipient: str, outbox: Path = OUTBOX) -> Path: #TODO 3
    source = Path(source)
    if not source.is_file():
        raise FileNotFoundError(source)
    if not sender.isidentifier() or not recipient.isidentifier():
        raise ValueError("Используйте имя из букв, цифр и _; первый символ — не цифра")
    outbox.mkdir(parents=True, exist_ok=True)
    manifest = {
        "version": 1,
        "sender": sender,
        "recipient": recipient,
        "filename": source.name,
        "size_bytes": source.stat().st_size,
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sha256": sha256_file(source),
    }
    package = outbox / f"{sender}__{recipient}__{source.stem}.zip"
    if package.exists():
        raise FileExistsError("Пакет с таким именем существует: " + str(package))
    with ZipFile(package, "w", compression=ZIP_DEFLATED) as archive:
        description = json.dumps(manifest, ensure_ascii=False)
        archive.writestr("manifest.json", description)
        archive.write(source, "files/" + source.name)
    return package


def receive_package(package: Path, inbox: Path = INBOX, recipient: Optional[str] = None) -> Path: #TODO 4
    inbox.mkdir(parents=True, exist_ok=True)
    with ZipFile(package, "r") as archive:
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        name = manifest["filename"]
        if not isinstance(name, str) or name == "":
            raise ValueError("Недопустимое имя файла")
        if name.endswith(".") or name.endswith(" "):
            raise ValueError("Имя не должно заканчиваться точкой или пробелом")
        for char in name:
            if char in '/\\:*?"<>|' or ord(char) < 32:
                raise ValueError("Нужно имя файла без пути и запрещённых символов")

        base = name.split(".")[0]
        base = base.rstrip().upper()
        devices = [
            "CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$",
            "COM[1-9¹²³]", "LPT[1-9¹²³]"
        ]
        for pattern in devices:
            if fnmatch.fnmatch(base, pattern):
                raise ValueError("Это имя устройства Windows")

        if recipient is not None and manifest.get("recipient") != recipient:
            raise ValueError("Пакет предназначен другому получателю")
        if "files/" + name not in archive.namelist():
            raise ValueError("В пакете нет указанного файла")
        content = archive.read("files/" + name)
        size = manifest.get("size_bytes")
        if type(size) is not int or len(content) != size:
            raise ValueError("Размер файла не совпадает с манифестом")
        checksum = hashlib.sha256(content).hexdigest()
        if checksum != manifest.get("sha256"):
            raise ValueError("Контрольная сумма SHA-256 не совпадает")
    destination = inbox / name
    with destination.open("xb") as file:
        file.write(content)
    return destination


def save_report(items: list[dict], path: Path) -> None: #TODO 5
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["name", "relative_path", "size_bytes", "modified"]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(items)


def main() -> None:
    parser = argparse.ArgumentParser(description="Файловая почта (учебная практика)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("prepare", help="Создать учебные файлы")
    scan = sub.add_parser("scan", help="Поиск файлов в workspace/data")
    scan.add_argument("--pattern", default="*", help="Например, *.txt")
    scan.add_argument("--min-size", type=int, default=0)
    pack = sub.add_parser("pack", help="Подготовить пакет для соседней команды")
    pack.add_argument("--file", default="notes.txt", help="Имя файла в workspace/data")
    pack.add_argument("--sender", required=True)
    pack.add_argument("--recipient", required=True)
    get = sub.add_parser("receive", help="Принять ZIP-пакет")
    get.add_argument("--package", required=True)
    get.add_argument("--recipient", required=True)
    sub.add_parser("report", help="Сохранить CSV-отчёт (дополнительное)")
    args = parser.parse_args()
    if args.command == "prepare":
        prepare()
    elif args.command == "scan":
        print(json.dumps(scan_files(DATA, args.pattern, args.min_size), ensure_ascii=False, indent=2))
    elif args.command == "pack":
        file = DATA / args.file
        print("Создан пакет:", create_package(file, args.sender, args.recipient))
    elif args.command == "receive":
        print("Принято:", receive_package(Path(args.package), INBOX, args.recipient))
    else:
        save_report(scan_files(DATA), WORK / "report.csv")
        print("Отчёт:", WORK / "report.csv")


if __name__ == "__main__":
    main()
