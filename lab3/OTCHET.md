# Отчет по ЛР3: SQLite CMDB + Ansible Facts

**Стенд:** web01 (192.168.0.156, nginx), db01 (192.168.0.155, PostgreSQL), app01 (192.168.0.157, BIND9).
**Control node:** honor (192.168.0.1), Ansible 14.x, inventory `~/git/cmdb/inventory/hosts.yml`.

## 1. Цель и схема решения

Цепочка: `Ansible Facts -> facts/*.json -> load_cmdb.py (нормализация) -> cmdb.db -> контроль изменений`.

- `schema.sql` — таблицы `ci` (PK ci_id, UNIQUE name) и `ci_attributes` (PK ci_id+attribute_name, FK на ci);
- `ansible all -m setup --tree lab3/facts/` — сбор facts в JSON по одному файлу на хост;
- `load_cmdb.py` — загрузчик: UPSERT CI (без дубликатов), UPSERT атрибутов с `source='ansible-facts'`
  и `collected_at`, печать отчета NEW / CHANGED (старое -> новое) / без изменений;
- атрибуты: hostname, os, os_version, os_family, kernel, arch, cpu_vcpus, ram_mb, ip_address,
  mac_address, dns_nameservers, uptime_seconds, virtualization.

## 2. Первый запуск (создание CI)

```
=== app01 (CI-APP01) — CI создан ===   атрибутов: 13 новых, 0 изменено, 0 без изменений
=== db01  (CI-DB01)  — CI создан ===   атрибутов: 13 новых, 0 изменено, 0 без изменений
=== web01 (CI-WEB01) — CI создан ===   атрибутов: 13 новых, 0 изменено, 0 без изменений
ИТОГО: 39 новых, 0 изменено, 0 без изменений. Данные CMDB обновлены.
```

Содержимое таблицы ci (verify.sql, SELECT * FROM ci):
```
CI-APP01|app01|Server|DNS|IT|High|In operation
CI-DB01 |db01 |Server|Database|IT|High|In operation
CI-WEB01|web01|Server|Web/Application|IT|High|In operation
```

Пример атрибутов CI-WEB01: Ubuntu 22.04, kernel 5.15.0-198-generic, x86_64, 1 vCPU, 1927 MB RAM,
192.168.0.156, MAC 00:50:56:38:dc:15, DNS 192.168.0.157, VMware.

## 3. Повторный запуск (доказательство отсутствия дубликатов)

Пересбор facts и повторная загрузка:
```
=== app01 (CI-APP01) — CI уже есть, обновляем атрибуты ===
  ~ uptime_seconds: 886 -> 1020
  атрибутов: 0 новых, 1 изменено, 12 без изменений
=== db01  (CI-DB01)  — CI уже есть, обновляем атрибуты ===
  ~ uptime_seconds: 1219 -> 1353
  атрибутов: 0 новых, 1 изменено, 12 без изменений
=== web01 (CI-WEB01) — CI уже есть, обновляем атрибуты ===
  ~ uptime_seconds: 1111 -> 1245
  атрибутов: 0 новых, 1 изменено, 12 без изменений
ИТОГО: 0 новых, 3 изменено, 36 без изменений. Данные CMDB обновлены.
```

Контрольные запросы:
```sql
SELECT ci_id,attribute_name,COUNT(*) FROM ci_attributes
GROUP BY ci_id,attribute_name HAVING COUNT(*)>1;   -- результат пуст (дубликатов нет)
SELECT COUNT(*) FROM ci;                            -- 3 (не выросло)
```

## 4. Отчет о найденных и измененных данных

Единственное изменение между прогонами — рост `uptime_seconds` у всех трёх CI
(886->1020, 1219->1353, 1111->1245 сек). Это корректное поведение CMDB: инфраструктурные
атрибуты (ОС, ядро, CPU, RAM, IP, MAC) зафиксированы без изменений, изменившееся значение
обновлено на месте (UPSERT), дубликатов не создано. Столбец `collected_at` фиксирует
время последнего сбора (2026-10-21T15:59:53+00:00), `source` — источник (ansible-facts).

## 5. Выводы

- SQLite пригодна как учебное хранилище CMDB: схема из двух таблиц покрывает CI и атрибуты;
- UPSERT (`ON CONFLICT ... DO UPDATE`) обеспечивает идемпотентность загрузки;
- Ansible Facts — готовый нормализованный источник технических данных, не требуется агентов
  на хостах сверх SSH;
- контроль изменений сводится к сравнению старого и нового значения атрибута при загрузке.

## Приложение. Состав поставки
`cmdb.db`, `schema.sql`, `load_cmdb.py`, `verify.sql`, каталог `facts/`, настоящий отчет.
