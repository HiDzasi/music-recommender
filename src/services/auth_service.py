"""Auth Service"""
import hashlib
from typing import Optional, Dict, Any
from src.core.database import Database


class AuthService:
    """Сервис авторизации"""
    
    @staticmethod
    def _hash_password(password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()
    
    @classmethod
    async def register(cls, username: str, email: str, password: str, age: int = None, country: str = None) -> dict:
        """Регистрация пользователя"""
        password_hash = cls._hash_password(password)
        
        try:
            row = await Database.fetchrow(
                """INSERT INTO users (username, email, password_hash, age, country)
                   VALUES ($1, $2, $3, $4, $5) RETURNING user_id, username, email, subscription_type""",
                username, email, password_hash, age, country
            )
            
            if row:
                await Database.execute(
                    """INSERT INTO user_profile (user_id, preferences, long_term_stats)
                       VALUES ($1, $2::jsonb, $3::jsonb)""",
                    row['user_id'], '{"top_genres": []}', '{"total_events": 0}'
                )
                return dict(row)
        except Exception as e:
            if "unique" in str(e).lower():
                raise ValueError("Username или email уже существует")
            raise
        return None
    
    @classmethod
    async def login(cls, username: str, password: str) -> dict:
        """Вход пользователя"""
        password_hash = cls._hash_password(password)
        
        row = await Database.fetchrow(
            """SELECT user_id, username, email, subscription_type, age, country
               FROM users WHERE username = $1 AND password_hash = $2""",
            username, password_hash
        )
        
        return dict(row) if row else None
    
    @classmethod
    async def get_user(cls, user_id: int) -> dict:
        """Получить пользователя"""
        row = await Database.fetchrow(
            """SELECT user_id, username, email, subscription_type, age, country FROM users WHERE user_id = $1""",
            user_id
        )
        return dict(row) if row else None
    
    @classmethod
    async def update_user(cls, user_id: int, **kwargs) -> bool:
        """Обновить пользователя"""
        if not kwargs:
            return False
        
        set_clause = ', '.join(f'{k} = ${i+1}' for i, k in enumerate(kwargs.keys()))
        values = list(kwargs.values()) + [user_id]
        
        await Database.execute(
            f"UPDATE users SET {set_clause} WHERE user_id = ${len(values)}",
            *values
        )
        return True
    
    @classmethod
    async def get_all_users(cls, limit: int = 50) -> list:
        """Получить всех пользователей"""
        rows = await Database.fetch(
            "SELECT user_id, username, email, subscription_type FROM users ORDER BY user_id LIMIT $1",
            limit
        )
        return [dict(row) for row in rows]
