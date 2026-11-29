"""Insert one include into one existing server block, with nginx validation/rollback."""

import argparse
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

INCLUDE = "include /etc/nginx/snippets/jlinux-week5.conf;"
TOKENS = re.compile(r"""\#[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[{};]|[^\s{};#]+""")


def insert_include(text, index=None):
    tokens = [match for match in TOKENS.finditer(text) if not match.group().startswith("#")]
    active = " ".join(token.group() for token in tokens)
    if "include /etc/nginx/snippets/jlinux-week5.conf ;" in active:
        return text
    opens = []
    directive = []
    for token in tokens:
        value = token.group()
        if value == "{":
            if directive == ["server"]:
                opens.append(token.end())
            directive = []
        elif value in ("}", ";"):
            directive = []
        else:
            directive.append(value)
    if not opens:
        raise ValueError("Tiedostossa ei ole aktiivista server-lohkoa")
    if index is None and len(opens) != 1:
        raise ValueError(f"Tiedostossa on {len(opens)} server-lohkoa. Valitse --server-index N.")
    selected = 1 if index is None else index
    if not 1 <= selected <= len(opens):
        raise ValueError("Virheellinen server-lohkon numero")
    position = opens[selected - 1]
    return text[:position] + "\n    " + INCLUDE + text[position:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--server-index", type=int)
    args = parser.parse_args()
    path = args.site.resolve(strict=True)
    enabled = Path("/etc/nginx/sites-enabled")
    if not any(p.resolve() == path for p in enabled.iterdir()):
        raise SystemExit("Valittu tiedosto ei ole käytössä sites-enabled-hakemistossa")
    original = path.read_text()
    updated = insert_include(original, args.server_index)
    if updated == original:
        print("Include on jo paikallaan.")
        return
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    backup = Path("/var/backups") / f"jlinux-week5-nginx-{stamp}.conf"
    shutil.copy2(path, backup)
    try:
        path.write_text(updated)
        subprocess.run(["nginx", "-t"], check=True)
        subprocess.run(["systemctl", "reload", "nginx"], check=True)
    except BaseException:
        shutil.copy2(backup, path)
        subprocess.run(["nginx", "-t"], check=False)
        subprocess.run(["systemctl", "reload", "nginx"], check=False)
        raise
    print(f"Lisättiin vain viikon 5 include. Varmuuskopio: {backup}")


if __name__ == "__main__":
    main()
