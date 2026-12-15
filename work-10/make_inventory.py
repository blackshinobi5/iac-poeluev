"""Сборка инвентаря Ansible из состава групп П8 и адресов текущего apply."""
import ipaddress
import json
import sys
from pathlib import Path

import yaml


def build_inventory(groups, addresses):
    if len(groups) != 2 or "sandbox" not in groups or {"all", "web", "ungrouped"} & groups.keys():
        raise ValueError("нужны sandbox и демонстрационная группа варианта")
    hosts = [host for members in groups.values() for host in members]
    if (set(hosts) != {"web-1", "web-2"} or len(hosts) != 2
            or groups["sandbox"] != ["web-1"] or set(addresses) != set(hosts)):
        raise ValueError("сверьте состав групп и имена узлов в public_ips")
    ips = {host: str(ipaddress.IPv4Address(value)) for host, value in addresses.items()}
    if len(set(ips.values())) != len(hosts):
        raise ValueError("адреса узлов совпали")
    children = {}
    for group, members in groups.items():
        children[group] = {"hosts": {host: {"ansible_host": ips[host]} for host in members}}
    return {"all": {"children": {"web": {"children": children}}}}


if __name__ == "__main__":
    try:
        groups = json.loads(Path(sys.argv[1]).read_text())
        inventory = build_inventory(groups, json.load(sys.stdin))
        print(yaml.safe_dump(inventory, sort_keys=False), end="")
    except (OSError, ValueError, TypeError, KeyError) as error:
        sys.exit(f"Ошибка инвентаря: {error}")
