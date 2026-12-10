import platform
from datetime import datetime

import psutil

from config import DISK_PATH


def get_metrics():
    # текущие показатели CPU, RAM и диска.
    cpu = psutil.cpu_percent(interval=1)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage(DISK_PATH)
    return cpu, mem, disk


def format_status(cpu, mem, disk) -> str:
    # преобразуем метрики в human-readable формат
    uptime_sec = int(datetime.now().timestamp() - psutil.boot_time())
    uptime_str = f"{uptime_sec // 3600}ч {(uptime_sec % 3600) // 60}м"
    return (
        f"Статус сервера ({platform.node()})\n"
        f"Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        f"CPU: {cpu}%\n"
        f"RAM: {mem.percent}% ({mem.used // 1024**2} / {mem.total // 1024**2} MB)\n"
        f"Диск: {disk.percent}% ({disk.used // 1024**3} / {disk.total // 1024**3} GB)\n"
        f"Uptime: {uptime_str}"
    )
