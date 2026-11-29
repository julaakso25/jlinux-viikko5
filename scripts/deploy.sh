#!/usr/bin/env bash
# Called by GitHub Actions over SSH after CI succeeds. Only Week 5 is restarted.
set -Eeuo pipefail
[[ $EUID == 0 ]] || { echo "Deployment requires sudo." >&2; exit 1; }
sha=${1:-}
[[ $sha =~ ^[a-f0-9]{40}$ ]] || { echo "Invalid commit SHA." >&2; exit 1; }
source /etc/jlinux-week5/deploy.conf
[[ $APP_PORT =~ ^[0-9]{4,5}$ && $APP_PORT -ge 1024 && $APP_PORT -le 65535 ]]
exec 9>/run/lock/jlinux-week5-deploy.lock
flock -w 120 9
base=/opt/jlinux-week5
archive=/home/ubuntu/jlinux-week5-upload/$sha.tgz
unit=/etc/systemd/system/jlinux-week5.service
snippet=/etc/nginx/snippets/jlinux-week5.conf
[[ -f $archive && ! -L $archive ]]
[[ ! -e $base/current || -L $base/current ]]
[[ $(mariadb -NBe 'SELECT @@global.read_only') == 0 ]]
nginx -t
# The user's earlier A pages must already work and remain available.
for path in viikko2 viikko3; do
    curl --fail --silent --show-error --max-time 15 --output /dev/null "http://127.0.0.1/$path/"
done
work=$(mktemp -d /var/lib/jlinux-week5/deploy.XXXXXXXX)
previous=$(readlink -f "$base/current" 2>/dev/null || true)
changed=0
save_original() {
    if [[ -f $1 ]]; then cp -a "$1" "$work/$2"; else touch "$work/$2.missing"; fi
}
restore_original() {
    if [[ -f $work/$2.missing ]]; then rm -f -- "$1"; else cp -a "$work/$2" "$1"; fi
}
save_original "$unit" unit
save_original "$snippet" snippet
rollback() {
    status=$?
    trap - ERR
    set +e
    if [[ $changed == 1 ]]; then
        echo "Deployment failed; restoring the previous Week 5 version." >&2
        restore_original "$unit" unit
        restore_original "$snippet" snippet
        if [[ -n $previous && -d $previous ]]; then
            ln -s "$previous" "$base/rollback-link-$$"
            mv -Tf "$base/rollback-link-$$" "$base/current"
            systemctl daemon-reload
            systemctl restart jlinux-week5.service
        else
            systemctl stop jlinux-week5.service
            rm -f -- "$base/current"
            systemctl daemon-reload
        fi
        nginx -t && systemctl reload nginx
    fi
    rm -rf -- "$work"
    exit "$status"
}
trap rollback ERR
release=$(mktemp -d "$base/releases/$sha.XXXXXXXX")
# Reject path escapes and links before extracting the tracked Git archive.
python3 - "$archive" <<'PY'
import pathlib, sys, tarfile
with tarfile.open(sys.argv[1]) as archive:
    for member in archive.getmembers():
        p = pathlib.PurePosixPath(member.name)
        if p.is_absolute() or '..' in p.parts or not (member.isfile() or member.isdir()):
            raise SystemExit('Unsafe archive member: ' + member.name)
PY
chown ubuntu:ubuntu "$release"
chmod 750 "$release"
sudo -u ubuntu tar -xzf "$archive" -C "$release" --no-same-owner --no-same-permissions
sudo -u ubuntu python3 -m venv "$release/.venv"
sudo -u ubuntu "$release/.venv/bin/pip" install --disable-pip-version-check \
    --require-virtualenv -r "$release/requirements.txt"
printf '%s\n' "$sha" > "$release/REVISION"
mariadb < "$release/schema.sql"
chown -R root:jlweek5 "$release"
chmod -R u=rwX,g=rX,o= "$release"
changed=1
sed "s/__APP_PORT__/$APP_PORT/g" "$release/config/nginx-location.conf" > "$snippet"
sed "s/__APP_PORT__/$APP_PORT/g" "$release/config/jlinux-week5.service" > "$unit"
chmod 644 "$snippet" "$unit"
nginx -t
ln -s "$release" "$base/next-link-$$"
mv -Tf "$base/next-link-$$" "$base/current"
systemctl daemon-reload
systemctl enable jlinux-week5.service
systemctl restart jlinux-week5.service
systemctl reload nginx
python3 "$release/scripts/verify_health.py" "http://127.0.0.1:$APP_PORT/viikko5/health" "$sha"
python3 "$release/scripts/verify_health.py" "http://127.0.0.1/viikko5/health" "$sha"
for path in viikko2 viikko3; do
    curl --fail --silent --show-error --max-time 15 --output /dev/null "http://127.0.0.1/$path/"
done
trap - ERR
rm -rf -- "$work"
echo "DEPLOY OK: $sha; previous pages are reachable."

