"""
Мониторинг uptime_seconds: контроль непредвиденных перезагрузок.
Сравнивает текущие ansible_facts с предыдущим состоянием в cmdb.db.
Если uptime уменьшился - фиксируем ALERT (перезагрузка).

Порядок запуска (ОБЯЗАТЕЛЬНО из корня проекта ~/git/cmdb):
1. ansible all -m setup --tree lab3/facts/
2. python3 lab3/check_reboots.py
3. cd lab3 && python3 load_cmdb.py
"""

import json
import sqlite3
import glob
import sys
import time
from pathlib import Path

DB = "lab3/cmdb.db"
FACTS_DIR = "lab3/facts"
MAX_FACTS_AGE_SEC = 3600


def get_uptime_from_facts(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("ansible_facts", {}).get("ansible_uptime_seconds")


def check_facts_freshness(files):
    """Проверяет, что facts свежие."""
    now = time.time()
    stale = []
    for f in files:
        age = now - Path(f).stat().st_mtime
        if age > MAX_FACTS_AGE_SEC:
            stale.append((Path(f).name, int(age)))
    return stale


def main():
    # Защита: проверяем, что мы в корне проекта
    if not Path("ansible.cfg").exists():
        print("ОШИБКА: ansible.cfg не найден в текущей директории.")
        print("Запускайте скрипт из корня проекта: cd ~/git/cmdb")
        sys.exit(3)

    if not Path(DB).exists():
        print(f"CMDB еще не инициализирована ({DB} не найден).")
        print("Сначала: cd lab3 && python3 load_cmdb.py")
        sys.exit(5)

    files = sorted(
        f for f in glob.glob(str(Path(FACTS_DIR) / "*")) if Path(f).is_file()
    )
    if not files:
        print(f"В каталоге {FACTS_DIR}/ нет файлов.")
        print("Сначала: ansible all -m setup --tree lab3/facts/")
        sys.exit(1)

    # Проверка свежести facts
    stale = check_facts_freshness(files)
    if stale:
        print("=" * 60)
        print(" ВНИМАНИЕ: обнаружены УСТАРЕВШИЕ facts-файлы!")
        print(" Возможно, ansible отработал вхолостую (нет inventory).")
        print("=" * 60)
        for name, age in stale:
            print(f"  {name:10} | возраст: {age} сек ({age//60} мин)")
        print("=" * 60)
        print(" Прерываю сравнение — нельзя доверять старым данным.")
        sys.exit(4)

    # 1. Читаем ПРЕДЫДУЩИЕ значения uptime из БД
    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    prev_uptimes = {}
    rows = cur.execute(
        "SELECT ci.name, attribute_value FROM ci_attributes "
        "JOIN ci ON ci.ci_id = ci_attributes.ci_id "
        "WHERE attribute_name = 'uptime_seconds'"
    ).fetchall()
    for name, val in rows:
        prev_uptimes[name] = int(val)
    conn.close()

    print("=" * 60)
    print(" МОНИТОРИНГ UPTIME (Контроль перезагрузок CI)")
    print("=" * 60)

    alerts = 0
    for fpath in files:
        hostname = Path(fpath).name
        curr_uptime = get_uptime_from_facts(fpath)
        if curr_uptime is None:
            continue

        if hostname not in prev_uptimes:
            print(
                f"[INIT]   {hostname:6} | Первое наблюдение. Uptime: {curr_uptime} сек."
            )
        else:
            prev_uptime = prev_uptimes[hostname]
            if curr_uptime < prev_uptime:
                print(
                    f"[ALERT]  {hostname:6} | ПЕРЕЗАГРУЗКА! Uptime упал: {prev_uptime} -> {curr_uptime} сек."
                )
                alerts += 1
            elif curr_uptime == prev_uptime:
                print(
                    f"[SUSPIC] {hostname:6} | Uptime НЕ изменился: {prev_uptime} -> {curr_uptime} сек."
                )
            else:
                delta = curr_uptime - prev_uptime
                print(
                    f"[OK]     {hostname:6} | Uptime растёт: {prev_uptime} -> {curr_uptime} сек. (+{delta}с)"
                )

    print("=" * 60)
    if alerts > 0:
        print(f" ВНИМАНИЕ: Зафиксировано {alerts} непредвиденных перезагрузок!")
        sys.exit(2)
    else:
        print(" Перезагрузок не обнаружено.")
    print("=" * 60)


if __name__ == "__main__":
    main()
