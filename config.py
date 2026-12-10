import os

import psutil
from dotenv import load_dotenv

load_dotenv()


def _get_env(name: str, required: bool = False, default=None, cast=str):
    value = os.getenv(name, default)
    if required and (value is None or value == ""):
        raise RuntimeError(
            f"Переменная окружения {name} обязательна и не задана в .env"
        )
    if value is None:
        return None
    return cast(value)


BOT_TOKEN: str = _get_env("BOT_TOKEN", required=True)
CHAT_ID: int = _get_env("CHAT_ID", required=True, cast=int)

REPORT_INTERVAL: int = _get_env("REPORT_INTERVAL", default=3600, cast=int)
CHECK_INTERVAL: int = _get_env("CHECK_INTERVAL", default=60, cast=int)

CPU_THRESHOLD: float = _get_env("CPU_THRESHOLD", default=90, cast=float)
RAM_THRESHOLD: float = _get_env("RAM_THRESHOLD", default=90, cast=float)
DISK_THRESHOLD: float = _get_env("DISK_THRESHOLD", default=90, cast=float)

ALERT_COOLDOWN: int = _get_env("ALERT_COOLDOWN", default=1800, cast=int)

# Путь, для которого считается использование диска.
# При запуске в Docker хостовой диск монтируется в /hostfs (см. docker-compose.yml),
# поэтому там нужно переопределить DISK_PATH=/hostfs в .env.
DISK_PATH: str = _get_env("DISK_PATH", default="/", cast=str)

# Если задан PROCFS_PATH (в Docker — /host/proc, см. docker-compose.yml),
# psutil будет читать метрики CPU/RAM из проброшенного хостового /proc,
# а не из /proc самого контейнера.
_PROCFS_PATH = _get_env("PROCFS_PATH", default=None, cast=str)
if _PROCFS_PATH:
    psutil.PROCFS_PATH = _PROCFS_PATH
