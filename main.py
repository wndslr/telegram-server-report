import asyncio
import logging

from aiogram import Bot

from config import BOT_TOKEN
from handlers import monitor_resources, periodic_report, router_dp

logging.basicConfig(level=logging.INFO)


async def main():
    bot = Bot(token=BOT_TOKEN)

    asyncio.create_task(periodic_report(bot))
    asyncio.create_task(monitor_resources(bot))

    await router_dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
