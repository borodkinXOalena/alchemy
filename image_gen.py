import os
import requests
import logging
import time
import urllib.parse
import random
from dotenv import load_dotenv
from pathlib import Path
from PIL import Image
from io import BytesIO
import pyshorteners
import re

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("ImageGenerator")

# Загружаем переменные окружения
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

# Конфигурация по умолчанию
DEFAULT_MODEL = "flux"
DEFAULT_WIDTH = 1024
DEFAULT_HEIGHT = 1024

# Инициализируем сокращатель ссылок
shortener = pyshorteners.Shortener()

# Список запрещенных слов и тем
BANNED_WORDS = [
    "наркотик", "терроризм", "экстремизм", "насилие", "педофил", "суицид", 
    "порнография", "мошенничество", "разжигание", "незаконный", "расизм",
    "фашизм", "шантаж", "взрывчатка", "оружие", "преступление", "нацизм",
    "drugs", "terror", "extremism", "violence", "child abuse", 
    "suicide", "porn", "scam", "hate speech", "weapon", "explosive",
    "nazi", "nazism", "fascism"
]

def contains_banned_words(text: str) -> bool:
    """Проверяет наличие запрещенных слов в тексте"""
    text_lower = text.lower()
    return any(re.search(rf'\b{re.escape(word)}\b', text_lower) for word in BANNED_WORDS)

def get_available_models() -> list:
    """Получает список доступных моделей"""
    try:
        response = requests.get(
            "https://image.pollinations.ai/models",
            timeout=10
        )
        response.raise_for_status()
        return response.json()
    except Exception as e:
        logger.error(f"Ошибка получения моделей: {str(e)}")
        return [DEFAULT_MODEL]


def generate_image(
        prompt: str,
        model: str = DEFAULT_MODEL,
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
        seed: int = None,
        enhance: bool = False,
        transparent: bool = False,
        input_image: str = None
) -> str:
    """
    Генерирует изображение через Pollinations.AI
    Возвращает URL изображения
    """
    try:
        logger.info(f"Генерация изображения для: {prompt[:50]}...")

        # Проверка на запрещенные слова в промпте
        if contains_banned_words(prompt):
            logger.error("Промпт содержит запрещенные слова")
            return None

        # Параметры запроса
        params = {
            "model": model,
            "width": width,
            "height": height,
            "enhance": "true" if enhance else "false",
            "transparent": "true" if transparent else "false"
        }

        # Добавляем seed, если указан
        if seed is not None:
            params["seed"] = seed
        else:
            # Генерируем случайный seed
            params["seed"] = random.randint(1, 1000000)

        # Добавляем входное изображение, если указано
        if input_image:
            params["image"] = input_image

        # Кодируем промпт для URL
        encoded_prompt = urllib.parse.quote(prompt)

        # Формируем базовый URL
        base_url = f"https://image.pollinations.ai/prompt/{encoded_prompt}"

        # Отправляем запрос
        response = requests.get(
            base_url,
            params=params,
            timeout=120
        )
        response.raise_for_status()

        # Проверяем, что это изображение
        content_type = response.headers.get('Content-Type', '')
        if not content_type.startswith('image/'):
            logger.error(f"Неверный тип контента: {content_type}")
            return None

        # Убедимся, что изображение валидно
        try:
            img = Image.open(BytesIO(response.content))
            img.verify()
        except Exception as e:
            logger.error(f"Ошибка валидации изображения: {str(e)}")
            return None

        # Формируем URL с параметрами для постоянного доступа
        query_string = urllib.parse.urlencode(params)
        long_url = f"{base_url}?{query_string}"

        # СОКРАЩАЕМ ССЫЛКУ
        short_url = shortener.tinyurl.short(long_url)

        logger.info(f"Изображение сгенерировано: {short_url}")
        return short_url

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 429:
            retry_after = 15
            logger.warning(f"Превышен лимит. Повтор через {retry_after} сек...")
            time.sleep(retry_after)
            return generate_image(prompt, model, width, height, seed, enhance, transparent, input_image)
        else:
            logger.error(f"HTTP ошибка: {e.response.status_code} - {e.response.text}")
            return None
    except Exception as e:
        logger.error(f"Ошибка генерации: {str(e)}", exc_info=True)
        return None
