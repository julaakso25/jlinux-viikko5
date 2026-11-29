#!/usr/bin/env bash
# One-time setup on server A. Does not replace any existing Nginx site.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $EUID == 0 ]] || { echo "Aja komento sudolla." >&2; exit 1; }
port=${1:-18505}
repository=${2:-}
[[ $port =~ ^[0-9]{4,5}$ && $port -ge 1024 && $port -le 65535 && $port != 11434 ]]
[[ $repository =~ ^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || {
    echo "Anna portti ja julkisen GitHub-repositorion HTTPS-osoite (ilman .git-päätettä)." >&2
    exit 1
}
[[ ! -e /etc/jlinux-week5/app.env ]] || {
    echo "Viikko 5 on jo alustettu. Älä luo salasanoja uudelleen: jatka seuraavaan vaiheeseen." >&2
    exit 1
}
systemctl is-active --quiet nginx
systemctl is-active --quiet mariadb
[[ $(mariadb -NBe 'SELECT @@global.read_only') == 0 ]] || {
    echo "Tämä on lukutilassa oleva tietokanta. Asenna A-palvelimelle." >&2; exit 1
}
[[ $(mariadb -NBe "SELECT COUNT(*) FROM mysql.user WHERE User='jlweek5'") == 0 ]] || {
    echo "jlweek5-tietokantakäyttäjä on jo olemassa. Selvitä aiempi asennus ensin." >&2; exit 1
}
python3 - "$port" <<'PY'
import socket, sys
assert sys.version_info >= (3, 10), 'Python 3.10 tai uudempi tarvitaan'
with socket.socket() as listener:
    listener.bind(('127.0.0.1', int(sys.argv[1])))
print('Valittu sovellusportti on vapaa:', sys.argv[1])
PY
free -h
df -h /
ss -ltnp
apt-get update
apt-get install -y python3-venv python3-pip curl ca-certificates
if ! id jlweek5 >/dev/null 2>&1; then
    useradd --system --user-group --home-dir /nonexistent --no-create-home \
        --shell /usr/sbin/nologin jlweek5
fi
install -d -o root -g jlweek5 -m 750 /etc/jlinux-week5 /var/lib/jlinux-week5
install -d -o root -g root -m 755 /opt/jlinux-week5 /opt/jlinux-week5/releases
umask 077
db_password=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
session_secret=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
db_socket=$(mariadb -NBe 'SELECT @@socket')
[[ $db_socket =~ ^/[A-Za-z0-9_./-]+$ && -S $db_socket ]]
printf '%s\n' "DB_PASSWORD=$db_password" "DB_SOCKET=$db_socket" "SECRET_KEY=$session_secret" \
    'MODEL_NAME=qwen2.5:0.5b' "REPOSITORY_URL=$repository" \
    'EVIDENCE_FILE=/var/lib/jlinux-week5/evidence.txt' 'COOKIE_SECURE=0' \
    > /etc/jlinux-week5/app.env
chown root:jlweek5 /etc/jlinux-week5/app.env
chmod 640 /etc/jlinux-week5/app.env
printf 'APP_PORT=%s\n' "$port" > /etc/jlinux-week5/deploy.conf
chmod 600 /etc/jlinux-week5/deploy.conf
mariadb < schema.sql
# Generated secrets contain hexadecimal characters only. Do not log this SQL.
mariadb <<SQL
SET SESSION sql_log_bin=0;
CREATE USER 'jlweek5'@'localhost' IDENTIFIED BY '$db_password';
GRANT SELECT, INSERT ON jlweek5.* TO 'jlweek5'@'localhost';
SQL
unset db_password session_secret
sed "s/__APP_PORT__/$port/g" config/nginx-location.conf \
    > /etc/nginx/snippets/jlinux-week5.conf
chmod 644 /etc/nginx/snippets/jlinux-week5.conf
echo "Alustus valmis. Seuraavaksi lisää Nginx-include ohjeen mukaan ja asenna Ollama."

