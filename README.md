# 🎵 Music Recommender ML System

Desktop-приложение для музыкальных рекомендаций с машинным обучением.

## 📋 Функционал

### 5 экранов:

1. **Авторизация** - регистрация, вход, выбор пользователя
2. **Каталог** - все треки, поиск, импорт аудиофайлов
3. **Рекомендации** - персональные top-10 на основе ML
4. **Плейлисты** - создание, редактирование, управление
5. **Анализ ML** - диагностика (таблицы, кластеры, профили)

## 🚀 Установка

```bash
# Установить зависимости
pip install -r desktop/requirements.txt

# Создать БД
psql -U postgres -c "CREATE DATABASE music_recommender;"

# Инициализировать схему
psql -U postgres -d music_recommender -f database/full_reset.sql

# Проверить подключение
python setup_db.py

# Запустить приложение
python desktop/app.py
```

## 🏗 Архитектура

```
music-recommender/
├── database/
│   └── full_reset.sql          # Схема БД
├── desktop/
│   ├── app.py                  # Главное приложение
│   ├── pages.py                # Страницы (Auth, Catalog)
│   ├── pages_extra.py          # Страницы (Recommendations, Playlists)
│   ├── pages_analysis.py       # Страница Analysis
│   └── requirements.txt
├── src/
│   ├── core/
│   │   ├── config.py           # Конфигурация
│   │   └── database.py         # DB connection pool
│   ├── ml/
│   │   ├── audio_extractor.py  # Librosa feature extraction
│   │   ├── feature_store.py    # Vector storage
│   │   ├── profile_engine.py   # User profiles
│   │   ├── retrieval_engine.py # Cosine similarity
│   │   ├── ranking_engine.py   # Rule-based ranking
│   │   ├── clustering_engine.py # K-means + PCA/t-SNE
│   │   └── recommendation_service.py # ML pipeline
│   └── services/
│       ├── auth_service.py
│       ├── track_service.py
│       ├── playlist_service.py
│       └── ml_service.py
└── setup_db.py
```

## 🧠 ML Pipeline

```
UserProfile = 0.7 × SessionProfile + 0.3 × LongTermProfile

SessionProfile = Σ(TrackVector × EventWeight)
  - play_complete: 1.0
  - like: 2.0
  - add_to_playlist: 1.5
  - play_start: 0.5
  - skip: -0.5 (игнорируется)

LongTermProfile = Σ(positive) − Σ(negative)
  - Positive: like, add_to_playlist, play_complete
  - Negative: skip, dislike

Retrieval: Cosine Similarity → top-100

Ranking: Score = α×sim_session + β×sim_long − γ×repeatPenalty
  - α = 0.5 (session weight)
  - β = 0.3 (long-term weight)
  - γ = 0.2 (repeat penalty)
  - + diversity bonus за новые жанры
```

## 🎯 Аудио-признаки (21 компонента)

1. tempo (норм.)
2. loudness
3. spectral_centroid
4. spectral_rolloff
5. spectral_flatness
6. spectral_contrast
7. high_freq_energy
8-19. MFCC (12 коэффициентов)
20. chroma_mean
21. major_minor_ratio

### Производные метрики:
- Danceability
- Energy
- Valence
- Acousticness
- Liveness
- Rhythmicity
- Brightness
- Aggressiveness

## 📊 База данных

**Таблицы:**
- `user` - пользователи
- `artist` - исполнители
- `track` - треки + audio_features (JSONB) + cluster_id
- `playlist` - плейлисты
- `playlist_track` - треки в плейлистах
- `interaction_event` - события (play, like, skip...)
- `user_profile` - предпочтения пользователей

## 🔧 Конфигурация

Изменить в `src/core/config.py`:

```python
@dataclass
class DBConfig:
    host: str = "localhost"
    port: int = 5432
    user: str = "postgres"
    password: str = "postgres"
    database: str = "music_recommender"
```

## 📥 Импорт треков

1. Открыть Каталог
2. Нажать "📥 Импорт"
3. Выбрать аудиофайл (mp3, wav, ogg, flac, m4a)
4. Признаки извлекутся автоматически через librosa

## 🎨 GUI

- **CustomTkinter** - современный интерфейс
- **Тёмная тема** по умолчанию
- **Асинхронные операции** - без зависаний
- **Встроенный плеер** - логирование событий

## 📈 Диагностика (Analysis)

1. **Таблица треков** - все признаки и метрики
2. **Кластеризация** - K-means с выбором k
3. **Визуализация** - PCA / t-SNE проекция
4. **Профиль** - breakdown Session/LongTerm
5. **Recommendations** - candidate set и scores

## 🚀 Расширение

Возможные улучшения:
- FAISS для ANN поиска
- Обучаемая ranking-модель
- Deep Learning эмбеддинги
- Контекстные рекомендации (время, настроение)
- A/B тестирование

## 📝 Лицензия

Прототип для учебных целей.
