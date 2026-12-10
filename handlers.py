import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message

from alerts import check_metric
from config import (
    CHAT_ID,
    CHECK_INTERVAL,
    CPU_THRESHOLD,
    DISK_THRESHOLD,
    RAM_THRESHOLD,
    REPORT_INTERVAL,
)
from metrics import format_status, get_metrics

router_dp = Dispatcher()


@router_dp.message(Command("status"))
async def cmd_status(message: Message):
    cpu, mem, disk = get_metrics()
    await message.answer(format_status(cpu, mem, disk))


async def periodic_report(bot: Bot):
    while True:
        try:
            cpu, mem, disk = get_metrics()
            await bot.send_message(CHAT_ID, format_status(cpu, mem, disk))
        except Exception as e:
            logging.error(f"Ошибка при отправке отчёта: {e}")
        await asyncio.sleep(REPORT_INTERVAL)


async def monitor_resources(bot: Bot):
    while True:
        try:
            cpu, mem, disk = get_metrics()
            await check_metric(bot, "cpu", cpu, CPU_THRESHOLD, "CPU")
            await check_metric(bot, "ram", mem.percent, RAM_THRESHOLD, "RAM")
            await check_metric(bot, "disk", disk.percent, DISK_THRESHOLD, "диску")
        except Exception as e:
            logging.error(f"Ошибка при проверке ресурсов: {e}")
        await asyncio.sleep(CHECK_INTERVAL)
