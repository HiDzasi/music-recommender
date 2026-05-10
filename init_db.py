"""
Инициализация базы данных через Python
"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.database import Database


SQL_SCRIPT = """
DROP TABLE IF EXISTS playlist_track CASCADE;
DROP TABLE IF EXISTS playlist CASCADE;
DROP TABLE IF EXISTS interaction_event CASCADE;
DROP TABLE IF EXISTS activity_session CASCADE;
DROP TABLE IF EXISTS track CASCADE;
DROP TABLE IF EXISTS album CASCADE;
DROP TABLE IF EXISTS artist CASCADE;
DROP TABLE IF EXISTS user_profile CASCADE;
DROP TABLE IF EXISTS users CASCADE;

CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    age INTEGER,
    country VARCHAR(100),
    subscription_type VARCHAR(20) DEFAULT 'free',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE artist (
    artist_id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    genre VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE track (
    track_id SERIAL PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    artist_id INTEGER REFERENCES artist(artist_id),
    genre VARCHAR(100),
    duration_seconds INTEGER,
    audio_features JSONB,
    cluster_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE activity_session (
    session_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id),
    start_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    end_time TIMESTAMP
);

CREATE TABLE interaction_event (
    event_id BIGSERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id),
    track_id INTEGER REFERENCES track(track_id),
    session_id INTEGER REFERENCES activity_session(session_id),
    event_type VARCHAR(50),
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE user_profile (
    user_id INTEGER PRIMARY KEY REFERENCES users(user_id),
    preferences JSONB,
    long_term_stats JSONB,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE playlist (
    playlist_id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id),
    name VARCHAR(255),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE playlist_track (
    playlist_id INTEGER REFERENCES playlist(playlist_id),
    track_id INTEGER REFERENCES track(track_id),
    added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (playlist_id, track_id)
);

INSERT INTO users (username, email, password_hash, age, country, subscription_type) VALUES
    ('user1', 'user1@test.com', '5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8', 25, 'RU', 'premium'),
    ('user2', 'user2@test.com', '5e884898da28047151d0e56f8dc6292773603d0d6aabbdd62a11ef721d1542d8', 30, 'US', 'free');

INSERT INTO artist (name, genre) VALUES
    ('The Beatles', 'Rock'),
    ('Daft Punk', 'Electronic'),
    ('Mozart', 'Classical'),
    ('Nirvana', 'Grunge'),
    ('Radiohead', 'Alternative');

INSERT INTO track (title, artist_id, duration_seconds, genre, audio_features) VALUES
    ('Come Together', 1, 259, 'Rock', '{"tempo": 82, "energy": 0.7, "danceability": 0.6, "valence": 0.5}'),
    ('Get Back', 1, 187, 'Rock', '{"tempo": 130, "energy": 0.8, "danceability": 0.7, "valence": 0.6}'),
    ('One More Time', 2, 320, 'Electronic', '{"tempo": 123, "energy": 0.9, "danceability": 0.9, "valence": 0.8}'),
    ('Smells Like Teen Spirit', 4, 301, 'Grunge', '{"tempo": 117, "energy": 0.95, "danceability": 0.6, "valence": 0.3}'),
    ('Creep', 4, 238, 'Grunge', '{"tempo": 92, "energy": 0.7, "danceability": 0.45, "valence": 0.2}'),
    ('No Surprises', 5, 229, 'Alternative', '{"tempo": 76, "energy": 0.35, "danceability": 0.3, "valence": 0.4}');

INSERT INTO user_profile (user_id, preferences, long_term_stats) VALUES
    (1, '{"top_genres": ["Rock", "Electronic"]}', '{"total_events": 0}'),
    (2, '{"top_genres": ["Grunge", "Alternative"]}', '{"total_events": 0}');
"""


async def init_database():
    print("=" * 60)
    print("Database initialization...")
    print("=" * 60)
    
    try:
        print("\n[1/3] Checking connection...")
        await Database.fetch("SELECT 1")
        print("OK - Connected")
        
        print("\n[2/3] Creating tables...")
        statements = [s.strip() for s in SQL_SCRIPT.split(';') if s.strip() and not s.strip().startswith('--')]
        
        for stmt in statements:
            try:
                await Database.execute(stmt)
            except Exception as e:
                if "already exists" not in str(e).lower() and "duplicate" not in str(e).lower():
                    print(f"  Warning: {e}")
        
        print("OK - Tables created")
        
        print("\n[3/3] Checking data...")
        users = await Database.fetchval('SELECT COUNT(*) FROM users')
        artists = await Database.fetchval("SELECT COUNT(*) FROM artist")
        tracks = await Database.fetchval("SELECT COUNT(*) FROM track")
        
        print(f"  Users: {users}")
        print(f"  Artists: {artists}")
        print(f"  Tracks: {tracks}")
        
        print("\n" + "=" * 60)
        print("DATABASE READY!")
        print("=" * 60)
        print("\nTest users:")
        print("  user1 / password (premium)")
        print("  user2 / password (free)")
        print("\nRun: python desktop/app.py")
        
        return True
        
    except Exception as e:
        print(f"\nERROR: {e}")
        print("\nCheck:")
        print("  1. PostgreSQL is running")
        print("  2. Password in src/core/config.py")
        print("  3. Database MSPIST exists")
        return False


if __name__ == "__main__":
    success = asyncio.run(init_database())
    sys.exit(0 if success else 1)
