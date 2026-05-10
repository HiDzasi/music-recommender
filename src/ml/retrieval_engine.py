"""
Retrieval Engine
Поиск кандидатов через cosine similarity
"""
import numpy as np
from typing import List, Tuple, Dict, Any
from src.ml.feature_store import FeatureStore
from src.core.database import Database


class RetrievalEngine:
    """Поиск кандидатов через cosine similarity"""
    
    def __init__(self, feature_store: FeatureStore = None):
        self.feature_store = feature_store or FeatureStore()
    
    @staticmethod
    def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """Cosine similarity между векторами"""
        v1 = np.array(vec1)
        v2 = np.array(vec2)
        
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        sim = np.dot(v1, v2) / (norm1 * norm2)
        return float(np.clip(sim, -1.0, 1.0))
    
    async def retrieve_candidates(
        self,
        user_profile_vector: List[float],
        excluded_track_ids: List[int] = None,
        top_n: int = 100
    ) -> List[Tuple[int, float]]:
        """
        Найти top-N кандидатов.
        
        Returns:
            Список (track_id, similarity_score)
        """
        if not user_profile_vector:
            return []
        
        excluded_track_ids = excluded_track_ids or []
        all_vectors = await self.feature_store.get_all_vectors()
        
        if not all_vectors:
            return []
        
        candidates = []
        
        for track_id, track_vector in all_vectors.items():
            if track_id in excluded_track_ids:
                continue
            
            similarity = self.cosine_similarity(user_profile_vector, track_vector)
            candidates.append((track_id, similarity))
        
        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates[:top_n]
    
    async def retrieve_with_metadata(
        self,
        user_profile_vector: List[float],
        excluded_track_ids: List[int] = None,
        top_n: int = 100
    ) -> List[Dict[str, Any]]:
        """Найти кандидатов с метаданными"""
        candidates = await self.retrieve_candidates(
            user_profile_vector, excluded_track_ids, top_n
        )
        
        if not candidates:
            return []
        
        track_ids = [c[0] for c in candidates]
        placeholders = ','.join(f'${i}' for i in range(1, len(track_ids) + 1))
        
        rows = await Database.fetch(
            f"""SELECT track_id, title, artist_id, genre, audio_features
                FROM track WHERE track_id IN ({placeholders})""",
            *track_ids
        )
        
        track_metadata = {row['track_id']: row for row in rows}
        
        result = []
        for track_id, score in candidates:
            metadata = track_metadata.get(track_id, {})
            result.append({
                'track_id': track_id,
                'score': score,
                'title': metadata.get('title', ''),
                'artist_id': metadata.get('artist_id'),
                'genre': metadata.get('genre'),
                'audio_features': metadata.get('audio_features'),
            })
        
        return result
    
    async def get_candidate_set_with_scores(
        self,
        user_profile_vector: List[float],
        excluded_track_ids: List[int] = None
    ) -> Dict[int, float]:
        """Получить все кандидаты с scores"""
        candidates = await self.retrieve_candidates(
            user_profile_vector, excluded_track_ids, top_n=1000
        )
        return {track_id: score for track_id, score in candidates}
