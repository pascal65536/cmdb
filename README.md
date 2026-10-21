# CMDB lab: Ansible-managed infrastructure

Учебный стенд: три Linux-хоста в VMware, управляемые Ansible.
Реализованы роли: network, dns, users, nginx, postgresql.

## Стенд

| Хост   | IP            | Роль                             | Ansible-группа |
|--------|---------------|----------------------------------|----------------|
| honor  | 192.168.0.1*  | Ansible control node             | —              |
| db01   | 192.168.0.155 | PostgreSQL 14, `app_database`    | databases      |
| web01  | 192.168.0.156 | nginx, `moodle.mkb2501.bit`      | web            |
| app01  | 192.168.0.157 | BIND9, зона `mkb2501.bit`        | dns            |

\* honor — рабочая станция, запускающая Ansible. В vmnet8 (NAT), шлюз `192.168.0.2`.

## Сетевая схема

```
        honor (Ansible)
             │
   ┌─────────┼─────────┐
   │         │         │
 db01      web01     app01
 .155      .156      .157
 Postgres  nginx     BIND9
           │ DNS     ▲
           └─────────┘
           moodle.mkb2501.bit
```

- Все три ВМ в одной подсети `192.168.0.0/24` (vmnet8 NAT, gateway `192.168.0.2`).
- DHCP в VMware NAT выключен, IP прописаны статически в netplan.
- app01 — DNS-сервер зоны `mkb2501.bit` (forward + reverse).
- web01 и db01 используют app01 как основной DNS.

## Функциональность

### DNS (роль `dns`, хост app01)
- BIND9, зона `mkb2501.bit` + обратная зона `0.168.192.in-addr.arpa`.
- Записи:
  - `ns1.mkb2501.bit` → 192.168.0.157
  - `db01.mkb2501.bit` → 192.168.0.155
  - `web01.mkb2501.bit` → 192.168.0.156
  - `app01.mkb2501.bit` → 192.168.0.157
  - CNAME: `www → ns1`, `moodle → web01`
- Forwarders: `192.168.0.2`, `1.1.1.1`.
- `systemd-resolved` отключён, BIND слушает :53.

### Web (роль `nginx`, хост web01)
- nginx, vhost `mkb2501` с `server_name mkb2501.bit www.mkb2501.bit moodle.mkb2501.bit`.
- Корень: `/var/www/mkb2501`, `index.html` рендерится из шаблона.
- `/health` возвращает `OK`.

Проверка:
```
curl -s http://moodle.mkb2501.bit/health
# → OK
```

### DB (роль `postgresql`, хост db01)
- PostgreSQL 14 + `postgresql-contrib`.
- `listen_addresses = '*'`, порт 5432.
- Пользователь `app_user` с паролем, БД `app_database` с владельцем `app_user`.
- `pg_hba.conf`: `host app_database app_user 0.0.0.0/0 scram-sha-256` (учебный режим; в проде — сузить до 192.168.0.0/24).

Проверка с web01:
```
psql -h db01.mkb2501.bit -U app_user -d app_database -c "SELECT version();"
```

### Users (роль `users`)
- Пользователи `pascal65536`, `student` на всех linux-хостах, в группе `sudo`.
- SSH-ключи раскладываются через `ansible.posix.authorized_key`.
- Пароли — задаются вручную (вариант C), не хранятся в git.

### Network (роль `network`)
- Рендерит `/etc/netplan/00-installer-config.yaml` из шаблона.
- Удаляет cloud-init netplan на managed-хостах.
- Перезапускает `systemd-networkd` + `systemd-resolved` при изменениях.
- Валидирует синтаксис перед применением.

## Использование

### Требования
- Ansible 14.x / ansible-core 2.21.x.
- Коллекции: `ansible.posix`, `community.general`, `community.postgresql`.

Установка:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
ansible-galaxy collection install -r requirements.yml
```

### Применение всего стенда
```bash
ansible-playbook playbooks/site.yml -K
```

### Отдельные роли
```bash
ansible-playbook playbooks/network.yml -K    # только network
ansible-playbook playbooks/dns.yml -K        # только DNS
ansible-playbook playbooks/web.yml -K        # только nginx
ansible-playbook playbooks/db.yml -K         # только PostgreSQL
```

### Обновление всех хостов

Ad-hoc (одной командой):
```bash
ansible all -b -K -m apt -a "update_cache=yes upgrade=dist autoremove=yes autoclean=yes"
```

Или плейбуком — `playbooks/upgrade.yml`:
```yaml
---
- name: Upgrade all Ubuntu hosts
  hosts: all
  become: true
  serial: 1                    # по очереди, не все разом
  tasks:
    - name: Full upgrade
      ansible.builtin.apt:
        upgrade: dist
        update_cache: true
        autoremove: true
        autoclean: true

    - name: Reboot if kernel updated
      ansible.builtin.reboot:
      when: ansible_facts['pkg_mgr'] is defined
```

```bash
ansible-playbook playbooks/upgrade.yml -K
```

### Bootstrap нового хоста
```bash
# В inventory/new_host.yml — один хост с ansible_user: pascal65536
ansible-playbook playbooks/bootstrap.yml \
  -i inventory/new_host.yml \
  -e "ansible_password=<пароль>" \
  -K
# После — добавить хост в inventory/hosts.yml под ansible_user: ansible
# И запустить site.yml
```

## Структура

```
cmdb/
├── ansible.cfg
├── requirements.txt / requirements.yml
├── inventory/
│   ├── hosts.yml
│   └── group_vars/all.yml
├── playbooks/
│   ├── db.yml, db_client.yml, bootstrap.yml
│   ├── site.yml, network.yml, common.yml,
│   ├── users.yml, dns.yml, web.yml,
│   ├── upgrade.yml, hostname.yml
│   └── files/ssh_keys/ansible.pub
└── roles/
    ├── network/
    ├── users/
    ├── dns/
    ├── nginx/
    └── postgresql/
```

## Проверка работы

```bash
# 1. Все хосты доступны
ansible all -m ping

# 2. DNS резолвит
ansible all -m shell -a 'dig @192.168.0.157 moodle.mkb2501.bit +short'

# 3. Web работает по имени
ansible all -m shell -a 'curl -s http://moodle.mkb2501.bit/health'

# 4. PostgreSQL доступен с web01 по имени
ssh pascal65536@192.168.0.156 'psql -h db01.mkb2501.bit -U app_user -d app_database -c "SELECT version();"'

# 5. Идемпотентность
ansible-playbook playbooks/site.yml -K
ansible-playbook playbooks/site.yml -K
# Второй прогон — changed=0
```

## Безопасность

**Стенд настроен в учебном режиме.** Для прода:

- Пароли PostgreSQL вынести в **Ansible Vault**.
- В `pg_hba.conf` заменить `0.0.0.0/0` на `192.168.0.0/24`.
- В BIND `allow-recursion { localhost; 192.168.0.0/24; }` — уже так.
- Закрыть UFW на всех хостах, кроме нужных портов.
- Отключить парольный вход по SSH, оставить только ключи.

## Автор

- ФИО: pascal65536
- Группа: mkb2501
- Дата: сентябрь 2026
