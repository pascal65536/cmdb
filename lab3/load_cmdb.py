#!/usr/bin/env python3
"""ЛР3: загрузчик Ansible Facts -> SQLite CMDB.

Читает JSON-файлы из каталога facts/ (ansible all -m setup --tree facts/),
создает/обновляет CI и их атрибуты в cmdb.db без дубликатов (UPSERT),
печатает отчет: что новое, что изменилось, что без изменений.
"""
import glob
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

DB = "cmdb.db"
FACTS_DIR = "facts"
SOURCE = "ansible-facts"

# Роли CI под наш стенд (web01 / db01 / app01)
ROLE_MAP = {
    "web01": "Web/Application",
    "db01": "Database",
    "app01": "DNS",
}

# (имя атрибута в CMDB, путь в Ansible Facts)
ATTRIBUTES = [
    ("hostname",       "ansible_hostname"),
    ("os",             "ansible_distribution"),
    ("os_version",     "ansible_distribution_version"),
    ("os_family",      "ansible_os_family"),
    ("kernel",         "ansible_kernel"),
    ("arch",           "ansible_architecture"),
    ("cpu_vcpus",      "ansible_processor_vcpus"),
    ("ram_mb",         "ansible_memtotal_mb"),
    ("ip_address",     "ansible_default_ipv4.address"),
    ("mac_address",    "ansible_default_ipv4.macaddress"),
    ("dns_nameservers","ansible_dns.nameservers"),
    ("uptime_seconds", "ansible_uptime_seconds"),
    ("virtualization", "ansible_virtualization_type"),
]


def get(facts, dotted, default=None):
    """Достать значение из facts по пути вида 'ansible_default_ipv4.address'."""
    cur = facts
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return default
    return cur


def normalize(value):
    """Список -> строка через запятую; остальное -> str."""
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        return ", ".join(str(v) for v in value)
    if isinstance(value, (dict,)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def main():
    files = sorted(f for f in glob.glob(str(Path(FACTS_DIR) / "*")) if Path(f).is_file())
    if not files:
        sys.exit(f"В каталоге {FACTS_DIR}/ нет файлов. "
                 f"Сначала: ansible all -m setup --tree {FACTS_DIR}/")

    # Если БД ещё нет — инициализируем схемой из schema.sql
    if not Path(DB).exists():
        schema_path = Path(__file__).parent / "schema.sql"
        if not schema_path.exists():
            sys.exit("cmdb.db не найден и рядом нет schema.sql")
        conn0 = sqlite3.connect(DB)
        conn0.executescript(schema_path.read_text(encoding="utf-8"))
        conn0.commit()
        conn0.close()

    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    collected_at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    total_new = total_changed = total_same = 0

    for filename in files:
        with open(filename, encoding="utf-8") as f:
            data = json.load(f)
        facts = data.get("ansible_facts", {})
        hostname = get(facts, "ansible_hostname")
        if not hostname:
            print(f"! Пропуск {filename}: нет ansible_hostname")
            continue

        ci_id = f"CI-{hostname.upper()}"
        ci_new = cur.execute(
            "SELECT 1 FROM ci WHERE name = ?", (hostname,)).fetchone() is None

        # CI: создать или обновить (без дубликатов)
        cur.execute(
            """INSERT INTO ci (ci_id, name, type, role, owner, criticality, status)
               VALUES (?, ?, 'Server', ?, 'IT', 'High', 'In operation')
               ON CONFLICT(name) DO UPDATE SET
                   role         = excluded.role,
                   criticality  = excluded.criticality,
                   status       = excluded.status""",
            (ci_id, hostname, ROLE_MAP.get(hostname, "Server")),
        )

        print(f"\n=== {hostname} ({ci_id}) — CI "
              f"{'создан' if ci_new else 'уже есть, обновляем атрибуты'} ===")

        n_new = n_changed = n_same = 0
        for attr_name, fact_key in ATTRIBUTES:
            value = normalize(get(facts, fact_key))
            if value is None:
                continue
            old = cur.execute(
                "SELECT attribute_value FROM ci_attributes "
                "WHERE ci_id = ? AND attribute_name = ?",
                (ci_id, attr_name)).fetchone()
            if old is None:
                status, n_new = "NEW", n_new + 1
            elif old[0] == value:
                status, n_same = "same", n_same + 1
            else:
                status, n_changed = "CHANGED", n_changed + 1
                print(f"  ~ {attr_name}: {old[0]} -> {value}")

            cur.execute(
                """INSERT INTO ci_attributes
                       (ci_id, attribute_name, attribute_value, source, collected_at)
                   VALUES (?, ?, ?, ?, ?)
                   ON CONFLICT(ci_id, attribute_name) DO UPDATE SET
                       attribute_value = excluded.attribute_value,
                       source          = excluded.source,
                       collected_at    = excluded.collected_at""",
                (ci_id, attr_name, value, SOURCE, collected_at),
            )

        total_new += n_new
        total_changed += n_changed
        total_same += n_same
        print(f"  атрибутов: {n_new} новых, {n_changed} изменено, "
              f"{n_same} без изменений")

    conn.commit()
    conn.close()
    print(f"\nИТОГО: {total_new} новых, {total_changed} изменено, "
          f"{total_same} без изменений. Данные CMDB обновлены.")


if __name__ == "__main__":
    main()
