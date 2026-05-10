# 🚀 Quick Start

## 1. Создать базу данных

```bash
# Войти в PostgreSQL
psql -U postgres

# Создать БД
CREATE DATABASE music_recommender;

# Выйти
\q

# Инициализировать схему
psql -U postgres -d music_recommender -f database/full_reset.sql
```

## 2. Настроить подключение

Открыть `src/core/config.py` и при необходимости изменить:

```python
@dataclass
class DBConfig:
    host: str = "localhost"
    port: int = 5432      # Ваш порт PostgreSQL
    user: str = "postgres"
    password: str = "postgres"  # Ваш пароль
    database: str = "music_recommender"
```

## 3. Установить зависимости

```bash
pip install -r desktop/requirements.txt
```

## 4. Запустить

```bash
# Вариант 1: через .bat (Windows)
run.bat

# Вариант 2: вручную
python setup_db.py      # Проверка БД
python desktop/app.py   # Запуск приложения
```

## 5. Войти в приложение

1. Открылось окно авторизации
2. Выбрать существующего пользователя (user1 / user2) **ИЛИ** создать нового
3. Попадёте на экран Рекомендаций

## 6. Импортировать музыку

1. Перейти в **Каталог**
2. Нажать **📥 Импорт**
3. Выбрать аудиофайл (mp3, wav, ogg, flac, m4a)
4. Признаки извлекутся автоматически

## 7. Получить рекомендации

1. Перейти в **Рекомендации**
2. Нажать **🔄 Обновить**
3. Послушать треки (▶) - профиль обновится
4. Обновить рекомендации - станут персонализированными

## 8. Анализ ML

1. Перейти в **Анализ ML**
2. Вкладка **Треки** - таблица со всеми признаками
3. Вкладка **Кластеры** - запустить K-means, выбрать PCA/t-SNE
4. Вкладка **Профиль** - breakdown Session/LongTerm профиля
5. Вкладка **Recommendations** - candidate set и scores

---

## 🔧 Troubleshooting

### Ошибка подключения к БД
- Проверить PostgreSQL запущен
- Проверить параметры в `src/core/config.py`
- Создать БД: `CREATE DATABASE music_recommender;`

### Ошибка импорта трека
- Проверить формат файла (mp3, wav, ogg, flac, m4a)
- Проверить установлен librosa: `pip install librosa`

### Пустые рекомендации
- Послушать несколько треков для формирования профиля
- Импортировать больше треков

### Ошибка ML модуля
- Установить зависимости: `pip install numpy scikit-learn librosa`

---

**Готово!** 🎉
