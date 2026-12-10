import logging
import platform
from datetime import datetime

from aiogram import Bot

from config import ALERT_COOLDOWN, CHAT_ID

# время последнего алерта по каждой метрике (для cooldown)
last_alert_time = {"cpu": 0, "ram": 0, "disk": 0}
# находится ли метрика сейчас в состоянии "проблема" (для детекта восстановления)
in_alert_state = {"cpu": False, "ram": False, "disk": False}


async def _send(bot: Bot, text: str, context: str):
    try:
        await bot.send_message(CHAT_ID, text)
    except Exception as e:
        logging.error(f"Ошибка при отправке сообщения ({context}): {e}")


async def check_metric(
    bot: Bot, metric_name: str, value: float, threshold: float, label: str
):
    now = datetime.now().timestamp()

    if value >= threshold:
        if not in_alert_state[metric_name]:
            # переход из нормального состояния в проблемное + моментальный alert
            in_alert_state[metric_name] = True
            last_alert_time[metric_name] = now
            text = (
                f"ВНИМАНИЕ: превышен порог по {label}\n"
                f"Сервер: {platform.node()}\n"
                f"Значение: {value}% (порог: {threshold}%)\n"
                f"Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            await _send(bot, text, "алерт")
        elif now - last_alert_time[metric_name] >= ALERT_COOLDOWN:
            # проблема не уходит долго, шлем повторный alert, но не чаще заданного cooldown
            last_alert_time[metric_name] = now
            text = (
                f"Проблема сохраняется: {label} всё ещё выше порога\n"
                f"Сервер: {platform.node()}\n"
                f"Значение: {value}% (порог: {threshold}%)\n"
                f"Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            await _send(bot, text, "повторный алерт")
    else:
        if in_alert_state[metric_name]:
            # только что восстановилась, шлем сообщение о восстановлении
            in_alert_state[metric_name] = False
            text = (
                f"Восстановлено: {label} вернулся в норму\n"
                f"Сервер: {platform.node()}\n"
                f"Текущее значение: {value}% (порог: {threshold}%)\n"
                f"Время: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            await _send(bot, text, "уведомление о восстановлении")
