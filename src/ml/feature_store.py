"""
Feature Store
Хранение и управление векторами признаков
"""
import numpy as np
from typing import Dict, List, Optional, Tuple
from src.core.database import Database


class FeatureStore:
    """Хранение векторов признаков треков"""
    
    def __init__(self):
        self._cache: Dict[int, List[float]] = {}
    
    async def save_track_features(self, track_id: int, features: dict) -> None:
        """
        Сохранить признаки трека в БД.
        
        Args:
            track_id: ID трека
            features: Dict с признаками
        """
        vector = features.get('feature_vector', [])
        
        await Database.execute(
            """UPDATE track SET audio_features = $1::jsonb, cluster_id = $2
               WHERE track_id = $3""",
            features, None, track_id
        )
        
        # Кэшируем вектор
        if vector:
            self._cache[track_id] = vector
    
    async def get_feature_vector(self, track_id: int) -> Optional[List[float]]:
        """
        Получить вектор признаков трека.
        
        Args:
            track_id: ID трека
            
        Returns:
            Вектор или None
        """
        if track_id in self._cache:
            return self._cache[track_id]
        
        row = await Database.fetchrow(
            "SELECT audio_features FROM track WHERE track_id = $1",
            track_id
        )
        
        if not row or not row['audio_features']:
            return None
        
        features = row['audio_features']
        vector = features.get('feature_vector', [])
        
        if vector:
            self._cache[track_id] = vector
        
        return vector
    
    async def get_all_vectors(self) -> Dict[int, List[float]]:
        """
        Получить все векторы признаков.
        
        Returns:
            Dict {track_id: vector}
        """
        rows = await Database.fetch(
            "SELECT track_id, audio_features FROM track WHERE audio_features IS NOT NULL"
        )
        
        result = {}
        for row in rows:
            features = row['audio_features']
            if features and 'feature_vector' in features:
                result[row['track_id']] = features['feature_vector']
                self._cache[row['track_id']] = features['feature_vector']
        
        return result
    
    async def get_feature_matrix(self) -> Tuple[np.ndarray, List[int]]:
        """
        Получить матрицу признаков для ML.
        
        Returns:
            (matrix, track_ids)
        """
        vectors = await self.get_all_vectors()
        
        if not vectors:
            return np.array([]), []
        
        track_ids = list(vectors.keys())
        matrix = np.array([vectors[tid] for tid in track_ids])
        
        return matrix, track_ids
    
    async def update_cluster_id(self, track_id: int, cluster_id: int) -> None:
        """Обновить ID кластера трека"""
        await Database.execute(
            "UPDATE track SET cluster_id = $1 WHERE track_id = $2",
            cluster_id, track_id
        )
    
    def clear_cache(self) -> None:
        """Очистить кэш"""
        self._cache.clear()
