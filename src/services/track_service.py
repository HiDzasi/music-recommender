"""Track Service"""
from typing import Optional, List, Dict, Any
from src.core.database import Database
from src.ml.feature_store import FeatureStore
from src.ml.audio_extractor import AudioFeatureExtractor


class TrackService:
    """Сервис треков"""
    
    @classmethod
    async def get_all(cls, limit: int = 100) -> List[Dict[str, Any]]:
        """Получить все треки"""
        rows = await Database.fetch(
            """SELECT t.track_id, t.title, t.artist_id, a.name as artist_name, 
                      t.album_id, t.genre, t.duration_seconds, t.audio_features, t.file_path
               FROM track t LEFT JOIN artist a ON a.artist_id = t.artist_id
               ORDER BY t.track_id LIMIT $1""",
            limit
        )
        return [dict(row) for row in rows]
    
    @classmethod
    async def search(cls, query: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Поиск треков"""
        rows = await Database.fetch(
            """SELECT t.track_id, t.title, t.artist_id, a.name as artist_name,
                      t.genre, t.duration_seconds, t.audio_features
               FROM track t LEFT JOIN artist a ON a.artist_id = t.artist_id
               WHERE t.title ILIKE $1 OR a.name ILIKE $1 OR t.genre ILIKE $1
               ORDER BY t.track_id LIMIT $2""",
            f"%{query}%", limit
        )
        return [dict(row) for row in rows]
    
    @classmethod
    async def get_by_id(cls, track_id: int) -> Optional[Dict[str, Any]]:
        """Получить трек по ID"""
        row = await Database.fetchrow(
            """SELECT t.track_id, t.title, t.artist_id, a.name as artist_name,
                      t.album_id, t.genre, t.duration_seconds, t.audio_features, t.file_path, t.cluster_id
               FROM track t LEFT JOIN artist a ON a.artist_id = t.artist_id
               WHERE t.track_id = $1""",
            track_id
        )
        return dict(row) if row else None
    
    @classmethod
    async def add_track(cls, title: str, artist_id: int, genre: str = None, 
                        duration: int = None, file_path: str = None, 
                        audio_features: dict = None) -> Optional[int]:
        """Добавить трек"""
        row = await Database.fetchrow(
            """INSERT INTO track (title, artist_id, genre, duration_seconds, file_path, audio_features)
               VALUES ($1, $2, $3, $4, $5, $6::jsonb) RETURNING track_id""",
            title, artist_id, genre, duration, file_path, audio_features
        )
        return row['track_id'] if row else None
    
    @classmethod
    async def get_or_create_artist(cls, artist_name: str, genre: str = None) -> int:
        """Получить или создать артиста"""
        row = await Database.fetchrow(
            "SELECT artist_id FROM artist WHERE name = $1",
            artist_name
        )
        
        if row:
            return row['artist_id']
        
        row = await Database.fetchrow(
            "INSERT INTO artist (name, genre) VALUES ($1, $2) RETURNING artist_id",
            artist_name, genre
        )
        return row['artist_id']
    
    @classmethod
    async def import_track_with_features(cls, file_path: str, title: str = None) -> Optional[Dict[str, Any]]:
        """Импортировать трек с извлечением признаков"""
        extractor = AudioFeatureExtractor()
        features = extractor.extract_all_features(file_path)
        
        if 'error' in features:
            raise ValueError(f"Ошибка извлечения признаков: {features['error']}")
        
        # Пытаемся извлечь название из пути
        if not title:
            import os
            title = os.path.splitext(os.path.basename(file_path))[0]
        
        artist_id = await cls.get_or_create_artist("Unknown Artist")
        
        track_id = await cls.add_track(
            title=title,
            artist_id=artist_id,
            audio_features=features,
            file_path=file_path,
            duration=int(features.get('duration', 0)) if 'duration' in features else None
        )
        
        if track_id:
            # Сохраняем в feature store
            await FeatureStore().save_track_features(track_id, features)
            return {'track_id': track_id, 'title': title, 'features': features}
        
        return None
    
    @classmethod
    async def get_all_with_clusters(cls) -> List[Dict[str, Any]]:
        """Получить все треки с cluster_id"""
        rows = await Database.fetch(
            """SELECT t.track_id, t.title, t.artist_id, a.name as artist_name,
                      t.genre, t.audio_features, t.cluster_id
               FROM track t LEFT JOIN artist a ON a.artist_id = t.artist_id
               ORDER BY t.track_id"""
        )
        return [dict(row) for row in rows]
