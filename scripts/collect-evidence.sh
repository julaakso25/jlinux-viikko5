#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo "Aja sudolla." >&2; exit 1; }
source /etc/jlinux-week5/deploy.conf
temporary=$(mktemp /var/lib/jlinux-week5/evidence.XXXXXXXX)
trap 'rm -f -- "$temporary"' EXIT
{
    printf 'Palvelintodisteet, UTC: '; date -u --iso-8601=seconds
    printf '\nKäynnistystunniste: '; cat /proc/sys/kernel/random/boot_id
    uptime -s
    printf '\nSERVICE STATUS\n'
    systemctl status jlinux-week5.service --no-pager --lines=5
    systemctl show jlinux-week5.service -p User -p Group
    systemctl is-enabled jlinux-week5.service ollama.service
    printf '\nLINUX USER\n'; getent passwd jlweek5
    printf '\nFILE PERMISSIONS (no environment file contents)\n'
    ls -ld /opt/jlinux-week5 /opt/jlinux-week5/current/ /etc/jlinux-week5
    ls -l /etc/jlinux-week5/app.env
    db_socket=$(mariadb -NBe 'SELECT @@socket')
    ls -l "$db_socket"
    printf '\nDATABASE GRANTS (authentication hash removed)\n'
    mariadb -Be "SHOW GRANTS FOR 'jlweek5'@'localhost';" \
        | sed -E 's/ IDENTIFIED .*/ [authentication details redacted]/'
    printf '\nMODEL\n'; ollama list; ollama ps
    printf '\nMEMORY\n'; free -h
    printf '\nDISK\n'; df -h /
    printf '\nLISTENING TCP PORTS\n'; ss -ltnp
    printf '\nRUNNING VERSION\n'
    curl --fail --silent --show-error "http://127.0.0.1:$APP_PORT/viikko5/health"
    printf '\n'
} > "$temporary"
install -o root -g jlweek5 -m 640 "$temporary" /var/lib/jlinux-week5/evidence.txt
echo "Todisteet päivitetty: /viikko5/docs/ . Tarkista sivu ennen palautusta."
