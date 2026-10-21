#!/usr/bin/env bash
# ============================================================
# Демонстрация configuration drift на web01 (BL-001, требование network)
#
# drift   — поднять лишний порт 8080 на web01 (python http.server)
# restore — убрать его, вернуться к baseline
#
# Пароль sudo (become) будет запрошен Ansible для каждой команды — это нормально.
#
# После `drift`   запусти: ansible-playbook lab4/baseline_check.yml -K
#                       -> проверка "Список портов" = FAIL (порт 8080)
# После `restore` повторный запуск -> все PASS
# ============================================================
set -euo pipefail

cd ~/git/cmdb
source .venv/bin/activate

case "${1:-}" in
  drift)
    echo ">> Создаю drift: лишний порт 8080 на web01..."
    ansible web01 -b -K -m shell -a \
      "nohup python3 -m http.server 8080 --bind 0.0.0.0 >/dev/null 2>&1 & sleep 1; ss -tln"
    echo ">> Теперь запусти: ansible-playbook lab4/baseline_check.yml -K"
    ;;
  restore)
    echo ">> Устраняю drift: останавливаю http.server на web01..."
    ansible web01 -b -K -m shell -a "pkill -f '[h]ttp.server 8080'; sleep 1; ss -tln"
    echo ">> Повторная проверка: ansible-playbook lab4/baseline_check.yml -K"
    ;;
  *)
    echo "Использование: $0 {drift|restore}"
    exit 1
    ;;
esac
