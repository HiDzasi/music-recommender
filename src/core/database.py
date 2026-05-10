"""Подключение к PostgreSQL"""
import asyncpg
from src.core.config import config
from typing import Optional, Any, List


class Database:
    """Управление соединениями с БД - одно соединение на запрос"""
    
    @classmethod
    async def _get_conn(cls):
        return await asyncpg.connect(
            host=config.host,
            port=config.port,
            user=config.user,
            password=config.password,
            database=config.database
        )
    
    @classmethod
    async def fetch(cls, query: str, *args) -> List[Any]:
        conn = await cls._get_conn()
        try:
            return await conn.fetch(query, *args)
        finally:
            await conn.close()
    
    @classmethod
    async def fetchrow(cls, query: str, *args) -> Optional[Any]:
        conn = await cls._get_conn()
        try:
            return await conn.fetchrow(query, *args)
        finally:
            await conn.close()
    
    @classmethod
    async def fetchval(cls, query: str, *args) -> Optional[Any]:
        conn = await cls._get_conn()
        try:
            return await conn.fetchval(query, *args)
        finally:
            await conn.close()
    
    @classmethod
    async def execute(cls, query: str, *args) -> str:
        conn = await cls._get_conn()
        try:
            return await conn.execute(query, *args)
        finally:
            await conn.close()
    
