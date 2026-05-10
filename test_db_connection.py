"""Проверка подключения к PostgreSQL"""
import asyncio
import asyncpg


async def test_connection():
    # ⚠️ ВСТАВЬТЕ ВАШ ПАРОЛЬ
    password = ""  
    
    print("Тест подключения к PostgreSQL...")
    print(f"Host: localhost:5432")
    print(f"User: postgres")
    print(f"Database: music_recommender")
    print(f"Password: {'*' * len(password) if password else '(пустой)'}")
    print()
    
    try:
        # Пробуем подключиться
        conn = await asyncpg.connect(
            host='localhost',
            port=5432,
            user='postgres',
            password=password,
            database='music_recommender'
        )
        
        print("✅ ПОДКЛЮЧЕНИЕ УСПЕШНО!")
        
        # Проверить таблицы
        tables = await conn.fetch("""
            SELECT table_name FROM information_schema.tables 
            WHERE table_schema = 'public'
        """)
        
        if tables:
            print(f"\n📊 Таблицы в БД ({len(tables)}):")
            for t in tables:
                print(f"   - {t['table_name']}")
        else:
            print("\n⚠️ БД пустая! Нужно запустить database/full_reset.sql")
        
        await conn.close()
        
    except asyncpg.exceptions.InvalidPasswordError:
        print("❌ ОШИБКА: Неверный пароль!")
        print("   Измените пароль в src/core/config.py")
        
    except asyncpg.exceptions.InvalidCatalogNameError:
        print("❌ ОШИБКА: База данных 'music_recommender' не существует!")
        print("   Создайте: psql -U postgres -c \"CREATE DATABASE music_recommender;\"")
        
    except Exception as e:
        print(f"❌ ОШИБКА: {e}")
        print("\nВозможные причины:")
        print("   1. PostgreSQL не запущен")
        print("   2. Неверный пароль")
        print("   3. База не создана")


if __name__ == "__main__":
    asyncio.run(test_connection())
