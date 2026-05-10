"""
Инициализация БД и запуск приложения
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.database import Database
from src.core.config import config


async def init_db():
    """Инициализация БД"""
    print(f"Подключение к БД: {config.database}@{config.host}:{config.port}")
    
    try:
        # Проверка подключения
        await Database.fetch("SELECT 1")
        print("✓ Подключение к БД успешно")
        
        # Проверка таблиц
        tables = await Database.fetch("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        """)
        
        table_names = [t['table_name'] for t in tables]
        required = ['user', 'track', 'artist', 'playlist', 'interaction_event']
        
        missing = [t for t in required if t not in table_names]
        if missing:
            print(f"⚠ Отсутствуют таблицы: {missing}")
            print("Запустите: psql -d music_recommender -f database/full_reset.sql")
        else:
            print("✓ Все таблицы присутствуют")
        
        # Проверка треков
        count = await Database.fetchval("SELECT COUNT(*) FROM track")
        print(f"📊 Треков в БД: {count}")
        
        if count == 0:
            print("⚠ База пуста. Импортируйте треки через Каталог → Импорт")
        
    except Exception as e:
        print(f"✗ Ошибка подключения: {e}")
        print("Проверите параметры в src/core/config.py")
        print("Или создайте БД: CREATE DATABASE music_recommender;")


def main():
    print("=" * 50)
    print("Music Recommender ML System - Setup")
    print("=" * 50)
    asyncio.run(init_db())
    print("=" * 50)
    print("\nДля запуска приложения:")
    print("  python desktop/app.py")
    print("\nИли через .bat файл:")
    print("  desktop_app.bat")


if __name__ == "__main__":
    main()
