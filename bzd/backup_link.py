"""The nightly data archive, downloadable from the app over Tailscale, and a weekly Telegram reminder to save a copy off the server.

    python -m bzd.backup_link        send the reminder now (the backup service does it on Sundays)

The app serves the newest archive at /backup/ultimo; the app listens only on the tailnet, so the link works only from the
owner's devices with Tailscale on. A plain link to download was the user's choice over a cloud account (9 Dec 2026).
"""
import os, sys
from pathlib import Path

URL = os.environ.get("BZD_APP_URL", "https://bzd.tail5e1e60.ts.net") + "/backup/ultimo"


def backup_dir():
    return Path(os.environ.get("BZD_BACKUP_DIR", Path.home() / "bzd-backups"))


def latest():
    files = sorted(backup_dir().glob("bzd-data-*.tar"))
    return files[-1] if files else None


def size_text(n):
    return f"{n / 1e9:.1f} GB".replace(".", ",")


def message(path):
    return (f"💾 Backup dei dati pronto ({size_text(path.stat().st_size)}). Scaricalo e tienilo fuori dal server:\n{URL}\n"
            "Si apre solo da un dispositivo con Tailscale acceso.")


def main(argv):
    from .alerts import send_text, telegram_ready
    from .recorder import load_env
    load_env()
    p = latest()
    if not p or not telegram_ready():
        print("nessun backup o Telegram non configurato")
        return 1
    send_text(message(p))
    print("promemoria mandato")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
