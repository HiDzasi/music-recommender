-- =============================================
-- MUSIC RECOMMENDER SYSTEM — ML PROTOTYPE
-- Упрощённая схема для ML-прототипа
-- =============================================

-- 1. УДАЛЕНИЕ ВСЕГО
-- =============================================
DROP TABLE IF EXISTS playlist_track CASCADE;
DROP TABLE IF EXISTS playlist CASCADE;
DROP TABLE IF EXISTS interaction_event CASCADE;
DROP TABLE IF EXISTS activity_session CASCADE;
DROP TABLE IF EXISTS track CASCADE;
DROP TABLE IF EXISTS album CASCADE;
DROP TABLE IF EXISTS artist CASCADE;
DROP TABLE IF EXISTS user_profile CASCADE;
DROP TABLE IF EXISTS "user" CASCADE;

-- 2. ТАБЛИЦЫ
-- =============================================

-- Пользователи
CREATE TABLE "user" (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    age INTEGER,
    country VARCHAR(100),
    subscription_type VARCHAR(20) DEFAULT 'free',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Исполнители
CREATE TABLE artist (
    artist_id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    genre VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_artist_name ON artist(name);

-- Альбомы
CREATE TABLE album (
    album_id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    artist_id INTEGER REFERENCES artist(artist_id) ON DELETE CASCADE,
    release_year INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Треки
CREATE TABLE track (
    track_id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    artist_id INTEGER REFERENCES artist(artist_id) ON DELETE CASCADE,
    album_id INTEGER REFERENCES album(album_id) ON DELETE SET NULL,
    file_path VARCHAR(500),
    duration_seconds INTEGER,
    genre VARCHAR(100),
    audio_features JSONB,
    cluster_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_track_title ON track(title);
CREATE INDEX idx_track_genre ON track(genre);

-- Сессии
CREATE TABLE activity_session (
    session_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES "user"(user_id) ON DELETE CASCADE,
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP,
    device_type VARCHAR(50)
);

-- События взаимодействия
CREATE TABLE interaction_event (
    event_id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES "user"(user_id) ON DELETE CASCADE,
    track_id INTEGER NOT NULL REFERENCES track(track_id) ON DELETE CASCADE,
    session_id INTEGER REFERENCES activity_session(session_id) ON DELETE SET NULL,
    event_type VARCHAR(50) NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_event_user ON interaction_event(user_id, timestamp);
CREATE INDEX idx_event_track ON interaction_event(track_id);

-- Профиль пользователя
CREATE TABLE user_profile (
    user_id INTEGER PRIMARY KEY REFERENCES "user"(user_id) ON DELETE CASCADE,
    preferences JSONB,
    long_term_stats JSONB,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Плейлисты
CREATE TABLE playlist (
    playlist_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES "user"(user_id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_playlist_user ON playlist(user_id);

-- Треки в плейлисте
CREATE TABLE playlist_track (
    playlist_id INTEGER NOT NULL REFERENCES playlist(playlist_id) ON DELETE CASCADE,
    track_id INTEGER NOT NULL REFERENCES track(track_id) ON DELETE CASCADE,
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (playlist_id, track_id)
);

-- 3. ТЕСТОВЫЕ ДАННЫЕ
-- =============================================

-- Пользователи (пароль: password)
INSERT INTO "user" (username, email, password_hash, age, country, subscription_type) VALUES
    ('user1', 'user1@test.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzS3MebAJu', 25, 'RU', 'premium'),
    ('user2', 'user2@test.com', '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewY5GyYzS3MebAJu', 30, 'US', 'free');

-- Артисты
INSERT INTO artist (name, genre) VALUES
    ('The Beatles', 'Rock'),
    ('Daft Punk', 'Electronic'),
    ('Mozart', 'Classical'),
    ('Nirvana', 'Grunge'),
    ('Radiohead', 'Alternative');

-- Треки (заглушки, реальные данные добавляются при импорте)
INSERT INTO track (title, artist_id, duration_seconds, genre, audio_features) VALUES
    ('Come Together', 1, 259, 'Rock', '{"tempo": 82, "energy": 0.7, "danceability": 0.6, "valence": 0.5}'),
    ('Get Back', 1, 187, 'Rock', '{"tempo": 130, "energy": 0.8, "danceability": 0.7, "valence": 0.6}'),
    ('One More Time', 2, 320, 'Electronic', '{"tempo": 123, "energy": 0.9, "danceability": 0.9, "valence": 0.8}'),
    ('Smells Like Teen Spirit', 4, 301, 'Grunge', '{"tempo": 117, "energy": 0.95, "danceability": 0.6, "valence": 0.3}'),
    ('Creep', 4, 238, 'Grunge', '{"tempo": 92, "energy": 0.7, "danceability": 0.45, "valence": 0.2}'),
    ('No Surprises', 5, 229, 'Alternative', '{"tempo": 76, "energy": 0.35, "danceability": 0.3, "valence": 0.4}');

-- Профили
INSERT INTO user_profile (user_id, preferences, long_term_stats) VALUES
    (1, '{"top_genres": ["Rock", "Electronic"]}', '{"total_events": 0}'),
    (2, '{"top_genres": ["Grunge", "Alternative"]}', '{"total_events": 0}');

SELECT 'Database created successfully!' AS result;
