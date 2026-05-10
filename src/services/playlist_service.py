"""Playlist Service"""
from typing import Optional, List, Dict, Any
from src.core.database import Database


class PlaylistService:
    """Сервис плейлистов"""
    
    @classmethod
    async def create(cls, user_id: int, name: str, description: str = None) -> Optional[int]:
        """Создать плейлист"""
        row = await Database.fetchrow(
            "INSERT INTO playlist (user_id, name, description) VALUES ($1, $2, $3) RETURNING playlist_id",
            user_id, name, description
        )
        return row['playlist_id'] if row else None
    
    @classmethod
    async def get_user_playlists(cls, user_id: int) -> List[Dict[str, Any]]:
        """Получить плейлисты пользователя"""
        rows = await Database.fetch(
            "SELECT playlist_id, name, description, created_at FROM playlist WHERE user_id = $1 ORDER BY playlist_id",
            user_id
        )
        return [dict(row) for row in rows]
    
    @classmethod
    async def get_by_id(cls, playlist_id: int) -> Optional[Dict[str, Any]]:
        """Получить плейлист по ID"""
        row = await Database.fetchrow(
            "SELECT playlist_id, user_id, name, description FROM playlist WHERE playlist_id = $1",
            playlist_id
        )
        return dict(row) if row else None
    
    @classmethod
    async def update(cls, playlist_id: int, name: str = None, description: str = None) -> bool:
        """Обновить плейлист"""
        updates = []
        values = []
        if name:
            updates.append("name = $" + str(len(values) + 1))
            values.append(name)
        if description is not None:
            updates.append("description = $" + str(len(values) + 1))
            values.append(description)
        
        if not updates:
            return False
        
        values.append(playlist_id)
        await Database.execute(
            f"UPDATE playlist SET {', '.join(updates)} WHERE playlist_id = ${len(values)}",
            *values
        )
        return True
    
    @classmethod
    async def delete(cls, playlist_id: int) -> bool:
        """Удалить плейлист"""
        result = await Database.execute("DELETE FROM playlist WHERE playlist_id = $1", playlist_id)
        return "DELETE" in result
    
    @classmethod
    async def add_track(cls, playlist_id: int, track_id: int) -> bool:
        """Добавить трек в плейлист"""
        try:
            await Database.execute(
                "INSERT INTO playlist_track (playlist_id, track_id) VALUES ($1, $2)",
                playlist_id, track_id
            )
            return True
        except Exception:
            return False  # Уже есть в плейлисте
    
    @classmethod
    async def remove_track(cls, playlist_id: int, track_id: int) -> bool:
        """Удалить трек из плейлиста"""
        result = await Database.execute(
            "DELETE FROM playlist_track WHERE playlist_id = $1 AND track_id = $2",
            playlist_id, track_id
        )
        return "DELETE" in result
    
    @classmethod
    async def get_tracks(cls, playlist_id: int) -> List[Dict[str, Any]]:
        """Получить треки плейлиста"""
        rows = await Database.fetch(
            """SELECT t.track_id, t.title, t.artist_id, a.name as artist_name,
                      t.genre, t.audio_features
               FROM playlist_track pt
               JOIN track t ON t.track_id = pt.track_id
               LEFT JOIN artist a ON a.artist_id = t.artist_id
               WHERE pt.playlist_id = $1
               ORDER BY pt.added_at""",
            playlist_id
        )
        return [dict(row) for row in rows]
