"""Конфигурация приложения"""
from dataclasses import dataclass


@dataclass
class DBConfig:
    host: str = "localhost"
    port: int = 5433
    user: str = "postgres"
    password: str = "0Ohi3sa09200k5e)"
    database: str = "MSPIST"

    @property
    def dsn(self) -> dict:
        return {
            "host": self.host,
            "port": self.port,
            "user": self.user,
            "password": self.password,
            "database": self.database,
        }


@dataclass 
class AppConfig:
    audio_folder: str = "./audio"
    max_upload_size: int = 50 * 1024 * 1024
    supported_formats: list = None
    
    def __post_init__(self):
        if self.supported_formats is None:
            self.supported_formats = [".mp3", ".wav", ".ogg", ".flac", ".m4a"]


config = DBConfig()
app_config = AppConfig()
