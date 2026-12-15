"""Внешняя HTTP-проверка по независимым условиям выпуска."""
import json
import sys
from html import escape
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen


def check_pages(addresses, release):
    if set(addresses) != {"web-1", "web-2"} or set(release["nodes"]) != set(addresses):
        raise ValueError("набор узлов расходится с заданием на выпуск")
    for host, node in release["nodes"].items():
        url = f"http://{addresses[host]}:{release['port']}/"
        try:
            with urlopen(url, timeout=10) as response:
                if response.status != 200 or response.geturl() != url:
                    raise ValueError(f"{host}: {response.status}, {response.geturl()}")
                body = response.read().decode("utf-8")
        except (OSError, URLError) as error:
            raise ValueError(f"{host}: запрос {url} не прошёл: {error}") from error
        fields = {"Префикс": release["prefix"], "Окружение": node["env"],
                  "Узел": host, "Редакция": node["revision"]}
        expected = [f"<h1>{escape(release['word'])}</h1>"]
        expected.extend(f"<p>{key}: {escape(str(value))}</p>" for key, value in fields.items())
        for marker in expected:
            if marker not in body:
                raise ValueError(f"{host}: в ответе {url} отсутствует {marker}")
        print(f"{host}: HTTP 200, {node['env']}, редакция {node['revision']}")


if __name__ == "__main__":
    try:
        check_pages(*(json.loads(Path(path).read_text(encoding="utf-8")) for path in sys.argv[1:]))
    except (ValueError, OSError, KeyError, TypeError) as error:
        sys.exit(f"Ошибка внешней проверки: {error}")
