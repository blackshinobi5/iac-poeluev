"""Опыты П10. Эталон файла и параметры исходной ВМ хранятся на рабочем месте."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from html import escape
from ipaddress import IPv4Address
import json
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def cloud(*args):
    output = subprocess.check_output(["yc", "compute", *args, "--format", "json"])
    return json.loads(output)


def utc(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(json.dumps(data).encode())
    Path(stream.name).replace(path)


def page_url(vm, release):
    interface = vm["network_interfaces"][0]
    address = interface["primary_v4_address"]["one_to_one_nat"]["address"]
    return f"http://{IPv4Address(address)}:{int(release['port'])}/"


def fetch(url):
    try:
        with urlopen(url, timeout=5) as response:
            if response.geturl() != url:
                raise ValueError(f"Перенаправление с {url} на {response.geturl()}")
            return response.status, response.read()
    except HTTPError as error:
        if error.geturl() != url:
            raise ValueError(f"Перенаправление с {url}") from error
        return error.code, b""


def record(release, name, path):
    vm = cloud("instance", "get", "--name", name + "-web-1", "--full")
    if not vm["boot_disk"].get("auto_delete"):
        raise ValueError("Проверьте удаление загрузочного диска вместе с исходной ВМ.")
    base = page_url(vm, release)
    status, body = fetch(base)
    marker = f"<p>Префикс: {escape(release['prefix'])}</p>".encode()
    if status != 200 or marker not in body:
        raise ValueError(f"На {base} не найдена страница своего варианта.")
    now = utc(time.time())
    original = f"{release['prefix']} {now}\n"
    port = int(input("Порт SSH [22]: ").strip() or 22)
    address = vm["network_interfaces"][0]["primary_v4_address"]["one_to_one_nat"]["address"]
    subprocess.run(["ssh", "-p", str(port), f"student@{address}",
                    "sudo tee /var/www/html/p10-marker.txt >/dev/null && sudo sync"],
                   input=original.encode(), check=True)
    status, body = fetch(base + "p10-marker.txt")
    if status != 200 or body != original.encode():
        raise ValueError("Исходный файл не прошёл проверку по HTTP.")
    interface = vm["network_interfaces"][0]
    data = dict(original=original, source=vm["id"], disk=vm["boot_disk"]["disk_id"],
                zone=vm["zone_id"], subnet=interface["subnet_id"],
                groups=interface["security_group_ids"], cloud_init=vm["metadata"]["user-data"])
    save(path, data)
    print(f"Исходная ВМ: {data['source']}\nДиск для снимка: {data['disk']}")
    print(original.strip(), sha256(body).hexdigest(), sep="\n")


def restore(release, name, path, data):
    snapshot = cloud("snapshot", "get", "--name", name + "-snap")
    if snapshot["status"] != "READY" or snapshot["source_disk_id"] != data["disk"]:
        raise ValueError("Нужен готовый снимок исходного диска П10.")
    disks = cloud("disk", "list")
    if any(disk["id"] == data["disk"] for disk in disks):
        raise ValueError("Исходный диск ещё существует. Сверьте его ID в облаке.")
    copy_name = name + "-restore"
    existing = next((vm for vm in cloud("instance", "list") if vm["name"] == copy_name), None)
    if existing:
        vm = cloud("instance", "get", "--id", existing["id"], "--full")
        disk = cloud("disk", "get", "--id", vm["boot_disk"]["disk_id"])
        if data.get("snapshot") != snapshot["id"] or disk.get("source_snapshot_id") != snapshot["id"]:
            raise ValueError(f"Имя {copy_name} уже занято. Проверьте ВМ и её диск.")
    else:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n") as config:
            config.write(data["cloud_init"])
            config.flush()
            data.update(start=time.time(), snapshot=snapshot["id"])
            save(path, data)
            vm = cloud("instance", "create", "--name", copy_name, "--zone", data["zone"],
                       "--platform", "standard-v3", "--cores", "2", "--core-fraction", "20",
                       "--memory", "2", "--preemptible", "--create-boot-disk",
                       f"snapshot-id={snapshot['id']},type=network-hdd,auto-delete=true",
                       "--network-interface", f"subnet-id={data['subnet']},nat-ip-version=ipv4,"
                       f"security-group-ids={','.join(data['groups'])}",
                       "--metadata-from-file", f"user-data={config.name}")
    if vm["id"] == data["source"]:
        raise ValueError("Для проверки нужна отдельная восстановленная ВМ.")
    url = page_url(vm, release) + "p10-marker.txt"
    original = data["original"].encode()
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            status, body = fetch(url)
        except (TimeoutError, URLError, ConnectionError):
            time.sleep(3)
            continue
        if status != 200 or body != original:
            raise ValueError(f"{url} HTTP {status}. Проверьте файл и исходный снимок.")
        end = time.time()
        print(f"Исходная ВМ: {data['source']}\nВосстановленная ВМ: {vm['id']}")
        print(f"{url} HTTP 200\n{body.decode().strip()}")
        print("SHA-256 до:   ", sha256(original).hexdigest())
        print("SHA-256 после:", sha256(body).hexdigest())
        print(f"{utc(data['start'])} → {utc(end)}\nВосстановление: {end - data['start']:.0f} с")
        return
    raise ValueError(f"Нет ответа от {url}. После проверки сети повторите команду restore.")


def check(release, name, data):
    vm = cloud("instance", "get", "--name", name + "-web-1", "--full")
    if vm["id"] == data["source"]:
        raise ValueError("В облаке ещё исходная песочница. Проверьте второй выпуск.")
    base = page_url(vm, release)
    status, body = fetch(base)
    print(f"{base} HTTP {status}")
    if status != 200 or f"<p>Префикс: {escape(release['prefix'])}</p>".encode() not in body:
        raise ValueError("Главная страница своего варианта не прошла проверку.")
    print(f"Префикс: {release['prefix']}")
    url = base + "p10-marker.txt"
    status, _ = fetch(url)
    print(f"{url} HTTP {status}")
    if status != 404:
        raise ValueError("Ожидался HTTP 404 для пользовательского файла.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("record", "restore", "check"))
    action = parser.parse_args().action
    release = json.loads(Path(__file__).with_name("release.json").read_text(encoding="utf-8"))
    folder = subprocess.check_output(["yc", "config", "get", "folder-id"], text=True).strip()
    name = release["prefix"] + "-work-10"
    key = sha256(f"{folder}/{name}".encode()).hexdigest()
    directory = Path.home() / ".local/state/iac-p10"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = directory / (key + ".json")
    if action == "record":
        record(release, name, path)
        return
    if not path.exists():
        raise ValueError("Нет эталона для этого варианта и каталога yc. Сначала нужен шаг record.")
    data = json.loads(path.read_bytes())
    if action == "restore":
        restore(release, name, path, data)
    else:
        check(release, name, data)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, IndexError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"П10: {error}")
