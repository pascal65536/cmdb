# ЛР3 — Ansible Facts -> SQLite CMDB (стенд cmdb: web01, db01, app01)

## Структура
Всё для лабораторной живёт в `~/git/cmdb/lab3/`:
```
cmdb/lab3/
├── schema.sql       # схема БД (ci, ci_attributes)
├── load_cmdb.py     # загрузчик facts -> БД + отчет об изменениях
├── verify.sql       # проверочные SELECT'ы
├── facts/           # сюда ansible пишет facts (файлы БЕЗ расширения!)
└── cmdb.db          # создастся при инициализации
```
Важно: `ansible -m setup --tree` создаёт файлы вида `facts/db01` (без .json).

## Подготовка (один раз, на honor)
```bash
sudo apt install sqlite3 -y          # если sqlite3 ещё нет
cd ~/git/cmdb && source .venv/bin/activate
mkdir -p lab3/facts
```

## 1. Сбор facts (из корня проекта — нужен ansible.cfg с inventory)
```bash
cd ~/git/cmdb
ansible all -m setup --tree lab3/facts/
ls lab3/facts/                       # app01  db01  web01
```

## 2. Инициализация БД и загрузка (уже из lab3/)
```bash
cd ~/git/cmdb/lab3
sqlite3 cmdb.db < schema.sql
python3 load_cmdb.py                 # выводит отчет: NEW / CHANGED / same
```

## 3. Проверка содержимого
```bash
sqlite3 cmdb.db < verify.sql
```

## 4. Повторный запуск — контроль дубликатов (для отчета)
```bash
cd ~/git/cmdb
rm -rf lab3/facts/* && ansible all -m setup --tree lab3/facts/
cd lab3 && python3 load_cmdb.py      # ожидаем: 0 новых, 0 изменено (либо только collected_at)
sqlite3 cmdb.db "SELECT ci_id,name FROM ci;"
sqlite3 cmdb.db "SELECT ci_id,attribute_name,COUNT(*) FROM ci_attributes GROUP BY ci_id,attribute_name HAVING COUNT(*)>1;"   # пусто = дубликатов нет
sqlite3 cmdb.db "SELECT COUNT(*) AS ci_count FROM ci;"  # 3, не растёт
```

## Что сдавать
- `cmdb.db`, `schema.sql`, `load_cmdb.py`
- вывод `load_cmdb.py` (первый и повторный запуск)
- результаты SELECT из verify.sql
- запрос на дубликаты с пустым результатом
