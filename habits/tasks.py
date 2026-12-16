import os
import requests
from celery import shared_task
from django.utils import timezone
from .models import Habit


@shared_task
def send_habit_reminders():
    """Проверяет привычки и отправляет напоминания в Telegram."""
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not bot_token:
        return "Токен не найден"

    now = timezone.localtime(timezone.now())
    current_time = now.time()

    habits = Habit.objects.filter(
        time__hour=current_time.hour,
        time__minute=current_time.minute
    )

    for habit in habits:
        if hasattr(habit.user, 'profile') and habit.user.profile.telegram_chat_id:
            chat_id = habit.user.profile.telegram_chat_id
            message = (
                f"🔔 Напоминание!\n"
                f"Пора выполнить: {habit.action}\n"
                f"Место: {habit.place}\n"
                f"Время: {habit.time.strftime('%H:%M')}"
            )
            send_telegram_message(bot_token, chat_id, message)

    return "Проверка завершена"


def send_telegram_message(token, chat_id, text):
    """Отправляет сообщение в Telegram."""
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {'chat_id': chat_id, 'text': text}
    try:
        requests.post(url, json=payload)
    except Exception as e:
        print(f"Ошибка отправки: {e}")
