# Отчет по ЛР4: Baseline и контроль конфигурации

**Baseline:** BL-001 v1.0, утверждена 2026-10-21, владелец pascal65536 (mkb2501).
**Область:** web01 (192.168.0.156, nginx), db01 (192.168.0.155, PostgreSQL 14), app01 (192.168.0.157, BIND9).
**Инструменты:** `baseline.yml` (требования), `baseline_check.yml` (Ansible, assert-проверки).
**Источники фактов:** `ss -tln`, `sshd -T`, `systemctl is-active`, `getent group sudo`.

## 1. Исходная проверка — все PASS

| CI | Требование | Факт | Источник | Статус |
|----|-----------|------|----------|--------|
| web01 | SSH порт 22 | 22 слушается | ss -tln | PASS |
| web01 | Порты [22, 80] | 22 80 | ss -tln | PASS |
| web01 | PermitRootLogin | prohibit-password | sshd -T | PASS |
| web01 | systemd-journald | active | systemctl is-active | PASS |
| web01 | sudo = {ansible, pascal65536, student} | ansible, pascal65536, student | getent group sudo | PASS |
| web01 | nginx active | active | systemctl is-active | PASS |
| db01 | SSH порт 22 | 22 слушается | ss -tln | PASS |
| db01 | Порты [22, 5432] | 22 5432 | ss -tln | PASS |
| db01 | PermitRootLogin | prohibit-password | sshd -T | PASS |
| db01 | systemd-journald | active | systemctl is-active | PASS |
| db01 | sudo = {ansible, pascal65536, student} | ansible, pascal65536, student | getent group sudo | PASS |
| db01 | postgresql active | active | systemctl is-active | PASS |
| app01 | SSH порт 22 | 22 слушается | ss -tln | PASS |
| app01 | Порты [22, 53] | 22 53 | ss -tln | PASS |
| app01 | PermitRootLogin | prohibit-password | sshd -T | PASS |
| app01 | systemd-journald | active | systemctl is-active | PASS |
| app01 | sudo = {ansible, pascal65536} | ansible, pascal65536 | getent group sudo | PASS |
| app01 | named active | active | systemctl is-active | PASS |

Итог playbook: `ИТОГ <host>: все проверки PASS` для всех трех CI, recap `failed=0`.

Замечание по формированию baseline: первый вариант требований выявил расхождения,
которые были учтены при утверждении v1.0: (1) `sshd -T` печатает `without-password`
(устаревший алиас prohibit-password) — оба написания приняты как соответствие;
(2) роль `users` покрывает группу linux, поэтому на app01 нет student —
состав sudo зафиксирован по CI; (3) loopback-порты (resolved 127.0.0.53:53,
rndc 127.0.0.1:953) исключены из контроля, т.к. не являются внешней поверхностью.

## 2. Создание configuration drift

Действие: `./drift_demo.sh drift` — на web01 в фоне поднят `python3 -m http.server 8080`
(порт 8080 вне утвержденного списка [22, 80]).

## 3. Повторная проверка — обнаружено отклонение

| CI | Требование | Факт | Источник | Статус |
|----|-----------|------|----------|--------|
| web01 | Порты [22, 80] | 22 80 8080 | ss -tln | **FAIL** |

Вывод playbook: `FAIL: фактические порты '22 80 8080', ожидались 22, 80` и
`ИТОГ web01: обнаружено отклонение от BL-001 (configuration drift!)`.
Остальные проверки web01 и все проверки db01/app01 остаются PASS —
контроль локализовал drift до CI и требования.

## 4. Решение по drift

Отклонение устранено: `./drift_demo.sh restore` (pkill http.server).
Повторная проверка `ansible-playbook lab4/baseline_check.yml -K` — все PASS,
итог `failed=0` по всем хостам. CI возвращен в утвержденное состояние.

## 5. Версионирование baseline

| Версия | Дата | Изменение | Причина |
|--------|------|-----------|---------|
| 1.0 | 2026-10-21 | Исходные требования (SSH, journald, порты, sudo, службы ролей) | Первичное утверждение |

Несоответствия, выявленные при первом прогоне (см. раздел 1), устранены
уточнением формулировок требований, а не изменением конфигурации —
перевыпуск версии не потребовался, изменения зафиксированы в комментариях baseline.yml.

## 6. Выводы

- Baseline сформулирована в измеримых проверках и отделена от способа проверки
  (baseline.yml / baseline_check.yml), что соответствует логике «требования →
  baseline → факт → сравнение → отклонение → решение»;
- автоматическая проверка обнаружила искусственный drift (лишний порт 8080)
  и локализовала его до CI web01 и требования network.allowed_ports;
- порядок действий при drift: зафиксировать FAIL → устранить → перепроверить;
  при устойчивом изменении требований выпускается новая версия baseline,
  старая не переписывается.

## Приложение. Состав поставки
`baseline.yml`, `baseline_check.yml`, `drift_demo.sh`, настоящий отчет.
