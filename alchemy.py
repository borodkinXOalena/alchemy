import os
import logging
import re
import asyncio
import random
from image_gen import generate_image
from pathlib import Path
from dotenv import load_dotenv
import httpx

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("Alchemist")

# Загружаем переменные окружения
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

# Получаем API-ключ
MISTRAL_API_KEY = os.getenv("MISTRAL_API_KEY")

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
    """Проверяет наличие запрещенных слов в тексте с учетом словоформ"""
    if not text:
        return False
        
    text_lower = text.lower()
    
    # Создаем шаблон для поиска целых слов
    pattern = r'\b(' + '|'.join(re.escape(word) for word in BANNED_WORDS) + r')\b'
    
    return bool(re.search(pattern, text_lower))

# Менеджер стилей генерации
class StyleManager:
    STYLES = {
        "realism": {
            "name": "🔬 Реализм",
            "text_marker": (
                "Режим: Реализм. Генерируй практичные, осуществимые сегодня идеи. "
                "Фокус на реальные решения, существующие технологии и практическую пользу. "
                "Исключи футуристические технологии и фантастические элементы. "
                "Для предметов (вилка, телефон) - акцент на пользе и применении. "
                "Для еды (котлета) - акцент на рецепте/происхождении."
            ),
            "image_keywords": "photorealistic, realistic, practical, modern design, everyday life, achievable",
            "response": "✅ Режим: Технологичный реализм. Буду предлагать практичные решения!"
        },
        "fantasy": {
            "name": "🐉 Фэнтези",
            "text_marker": "Режим: Фэнтези. Генерируй магическое описание с элементами абсурда. Используй волшебные элементы, мифические существа и загадочные технологии.",
            "image_keywords": "fantasy art, magical, cinematic, whimsical, mystical, ethereal",
            "response": "✨ Режим: Волшебное фэнтези. Готов создавать магические концепции!"
        },
        "random": {
            "name": "🎲 Случайный",
            "response": "🎲 Режим: Случайный стиль. Каждый запрос будет сюрпризом!"
        }
    }

    @classmethod
    def get_style(cls, style_name):
        return cls.STYLES.get(style_name)

    @classmethod
    def get_random_style(cls):
        return random.choice(["realism", "fantasy"])

def extract_title(idea_text: str) -> str:
    """Извлекает название идеи из текста"""
    match = re.search(r"🧪\s*([^\n<]+)", idea_text)
    if match:
        # Удаляем английское название в скобках
        title = re.sub(r'\([^)]*\)', '', match.group(1)).strip()
        return title
    return ""

async def generate_idea(concepts: list, style: str):
    """Генерирует креативную идею с учетом выбранного стиля"""
    try:
        if not MISTRAL_API_KEY:
            logger.error("❌ MISTRAL_API_KEY не найден в переменных окружения")
            return "⚠️ Ошибка конфигурации сервера. Пожалуйста, сообщите администратору."

        logger.info(f"🔮 Генерация идеи для: {concepts}")
        concepts_str = ", ".join(concepts)
        
        # Проверка на запрещенные слова в запросе
        if contains_banned_words(concepts_str):
            logger.warning(f"Обнаружены запрещенные слова в запросе: {concepts_str}")
            return "⚠️ Извините, но я не могу выполнить этот запрос."
        
        # Определяем стиль генерации
        if style == "random":
            current_style = StyleManager.get_random_style()
        else:
            current_style = style
            
        logger.info(f"Используемый стиль генерации: {current_style}")
        
        style_config = StyleManager.get_style(current_style)
        style_marker = style_config.get("text_marker", "")

        # Усиленный промпт с запретом на запрещенные темы
        banned_list_str = ", ".join(BANNED_WORDS)
        system_prompt = (
            "Ты 'Безумный Алхимик Идей'. Генерируй креативную концепцию НА РУССКОМ ЯЗЫКЕ, смешивая понятия. "
            f"{style_marker}\n\n"
            
            "СТРОГИЕ ЗАПРЕТЫ:\n"
            f"- Никогда не упоминай темы: {banned_list_str}\n"
            "- Никаких фантастических технологий в реалистичном режиме\n\n"
            
            "Формат вывода (ТОЛЬКО ТЕКСТ БЕЗ MARKDOWN, ИСПОЛЬЗУЙ HTML ДЛЯ ВЫДЕЛЕНИЯ):\n\n"
            "<b>🧪 [Название идеи на русском]</b>\n\n"
            "<b>💡 Суть:</b> [1 предложение - суть гибрида]\n\n"
            
            # Адаптивные разделы
            "ДАЛЕЕ ВЫБЕРИ РЕЛЕВАНТНЫЕ РАЗДЕЛЫ ИЗ:\n"
            "- <b>🍳 Рецепт:</b> ТОЛЬКО если идея связана с едой/напитками\n"
            "- <b>💼 Применение:</b> ТОЛЬКО для предметов/технологий/сервисов\n"
            "- <b>❤️ Польза:</b> ТОЛЬКО если есть явная практическая польза\n"
            "- <b>✨ Особенности:</b> ТОЛЬКО если есть уникальные характеристики\n\n"
            
            "ПРАВИЛА ВЫБОРА РАЗДЕЛОВ:\n"
            "1. Для еды (кофе, котлета) - ОБЯЗАТЕЛЬНО Рецепт\n"
            "2. Для предметов (вилка, телефон) - ОБЯЗАТЕЛЬНО Применение и Польза\n"
            "3. Особенности - ТОЛЬКО если действительно есть что-то уникальное\n"
            "4. Польза - ТОЛЬКО если неочевидна из других разделов\n\n"
            
            "Пример для 'кофе, музыка':\n"
            "<b>🧪 Музыкальный Эспрессо</b>\n\n"
            "<b>💡 Суть:</b> Кофе, который создает музыку под ваше настроение.\n\n"
            "<b>🍳 Рецепт:</b>\n"
            "Эспрессо + пена из тонированного молока + посыпка из звездчатого аниса\n\n"
            "<b>💼 Применение:</b>\n"
            "Умная кофемашина с сенсорами настроения\n\n"
            
            "Пример для 'вилка, телефон':\n"
            "<b>🧪 Умная Вилка</b>\n\n"
            "<b>💡 Суть:</b> Вилка с датчиками для анализа питания.\n\n"
            "<b>💼 Применение:</b>\n"
            "Измеряет состав пищи и передает данные на смартфон\n\n"
            "<b>❤️ Польза:</b>\n"
            "Помогает контролировать питание и калорийность"
        )

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Смешай на русском языке: {concepts_str}"}
        ]

        logger.info(f"Отправка запроса к Mistral API в стиле {current_style}...")
        
        url = "https://api.mistral.ai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {MISTRAL_API_KEY}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "mistral-medium",
            "messages": messages,
            "temperature": 0.7,
            "frequency_penalty": 0.5,
            "max_tokens": 1024
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, headers=headers, json=data, timeout=60)
            response.raise_for_status()
            chat_response = response.json()
            result = chat_response['choices'][0]['message']['content']
        
        # Проверка результата на запрещенные слова
        if contains_banned_words(result):
            logger.warning("Сгенерированная идея содержит запрещенные слова")
            return "⚠️ Извините, но я не могу выполнить этот запрос."
        
        logger.info("✅ Идея успешно сгенерирована")

        # Генерация изображения только для 1-3 понятий
        if 1 <= len(concepts) <= 3:
            try:
                logger.info("Попытка генерации изображения...")
                
                # Извлекаем название
                title = extract_title(result)
                if not title or len(title) < 3:
                    logger.warning(f"Не удалось извлечь название. Используем концепты: {concepts}")
                    title = " + ".join(concepts)
                
                # Формируем безопасный промпт для изображения
                image_prompt = (
                    f"Beautiful illustration, 4K resolution, digital art:\n"
                    f"Concept: {title}\n"
                )
                
                # Для разных стилей - разные описания
                if current_style == "realism":
                    image_prompt += (
                        f"Style: photorealistic, realistic, practical, modern design\n"
                        f"Details: everyday object, clean background, studio lighting\n"
                    )
                else:
                    image_prompt += (
                        f"Style: fantasy art, magical, cinematic, whimsical\n"
                        f"Details: mystical atmosphere, vibrant colors, dramatic lighting\n"
                    )
                
                # Упрощаем промпт для лучшей работы API
                image_prompt = image_prompt[:500]  # Ограничиваем длину
                logger.info(f"Упрощенный промпт для изображения: {image_prompt}")
                
                # Проверка промпта для изображения на банворды
                if contains_banned_words(image_prompt):
                    logger.warning("Промпт изображения содержит запрещенные слова")
                    return result + "\n\n⚠️ Изображение не сгенерировано из-за ограничений контента"
                
                # Попытки генерации изображения с разными моделями
                max_attempts = 3
                image_url = None
                
                for attempt in range(max_attempts):
                    try:
                        # Для реализма используем более реалистичные модели
                        if current_style == "realism":
                            models_to_try = ["realistic", "gptimage"]
                        else:
                            models_to_try = ["imagination", "fantasy"]
                            
                        current_model = models_to_try[attempt % len(models_to_try)]
                        logger.info(f"Попытка {attempt+1}: модель {current_model}")
                        
                        image_url = await asyncio.to_thread(
                            generate_image,
                            prompt=image_prompt,
                            model=current_model,
                            enhance=True,
                            seed=random.randint(1, 1000000)
                        )
                        
                        if image_url and image_url.startswith("http"):
                            logger.info(f"✅ Изображение сгенерировано: {image_url}")
                            # Для реализма добавляем ссылку отдельным сообщением
                            if current_style == "realism":
                                result += f"\n\n🎨 <a href='{image_url}'>Изображение концепции</a>"
                            else:
                                result += f"\n\n🎨 <a href='{image_url}'>Волшебное изображение</a>"
                            break
                    except Exception as e:
                        logger.error(f"Ошибка генерации (попытка {attempt+1}): {str(e)}")
                    
                    # Пауза между попытками
                    if attempt < max_attempts - 1:
                        await asyncio.sleep(3)
                else:
                    logger.error("Все попытки генерации изображения провалились")
                    result += "\n\n⚠️ Не удалось сгенерировать изображение (пробуйте позже)"
                    
            except Exception as e:
                logger.error(f"🚫 Ошибка при генерации изображения: {str(e)}", exc_info=True)
                result += "\n\n⚠️ Ошибка при создании изображения"
        else:
            logger.info(f"Пропуск генерации изображения для {len(concepts)} понятий")

        return result

    except httpx.HTTPStatusError as e:
        logger.error(f"Ошибка {e.response.status_code}: {e.response.text}")
        return "⚗️ Ошибка связи с алхимической лабораторией. Попробуй позже."
    except Exception as e:
        logger.error(f"🔥 Критическая ошибка генерации: {str(e)}", exc_info=True)
        return "⚗️ Алхимический реактор перегружен! Попробуй другие ингредиенты позже."