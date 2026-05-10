"""ML Service"""
from typing import Optional, List, Dict, Any
from src.core.database import Database
from src.ml.recommendation_service import MLRecommendationService, RecommendationResult
from src.ml.clustering_engine import ClusteringEngine
from src.ml.profile_engine import ProfileEngine


class MLService:
    """Сервис ML рекомендаций"""
    
    def __init__(self):
        self.recommendation_service = MLRecommendationService()
        self.clustering_engine = ClusteringEngine()
        self.profile_engine = ProfileEngine()
    
    async def get_recommendations(self, user_id: int, session_id: Optional[int] = None, limit: int = 10) -> RecommendationResult:
        """Получить рекомендации"""
        return await self.recommendation_service.generate_recommendations(user_id, session_id, limit)
    
    async def log_event(self, user_id: int, track_id: int, event_type: str, session_id: Optional[int] = None) -> None:
        """Записать событие"""
        await self.recommendation_service.log_event(user_id, track_id, event_type, session_id)
    
    async def get_recommendation_breakdown(self, user_id: int) -> Dict[str, Any]:
        """Детальная информация о рекомендациях"""
        return await self.recommendation_service.get_recommendation_breakdown(user_id)
    
    async def run_clustering(self, n_clusters: int = 5) -> Dict[int, int]:
        """Выполнить кластеризацию"""
        return await self.clustering_engine.fit_kmeans(n_clusters)
    
    async def get_visualization_data(self, method: str = 'pca', n_clusters: int = 5) -> Dict[str, Any]:
        """Получить данные для визуализации"""
        reduced, clusters = await self.clustering_engine.reduce_dimensions(method, 2, n_clusters)
        
        tracks = await Database.fetch(
            """SELECT track_id, title, genre FROM track ORDER BY track_id"""
        )
        
        points = []
        for i, track in enumerate(tracks):
            if i < len(reduced):
                points.append({
                    'track_id': track['track_id'],
                    'title': track['title'],
                    'genre': track['genre'],
                    'x': float(reduced[i][0]),
                    'y': float(reduced[i][1]),
                    'cluster': clusters.get(track['track_id'], 0)
                })
        
        return {'points': points, 'method': method}
    
    async def get_cluster_statistics(self) -> Dict[int, Dict[str, Any]]:
        """Статистика по кластерам"""
        rows = await Database.fetch("SELECT track_id, cluster_id FROM track WHERE cluster_id IS NOT NULL")
        cluster_mapping = {row['track_id']: row['cluster_id'] for row in rows}
        
        if not cluster_mapping:
            return {}
        
        return await self.clustering_engine.get_cluster_statistics(cluster_mapping)
    
    async def get_profile_breakdown(self, user_id: int) -> Dict[str, Any]:
        """Информация о профиле пользователя"""
        return await self.profile_engine.get_profile_breakdown(user_id)
    
    async def get_all_tracks_for_analysis(self) -> List[Dict[str, Any]]:
        """Получить все треки для анализа"""
        rows = await Database.fetch(
            """SELECT t.track_id, t.title, a.name as artist_name, t.genre, 
                      t.audio_features, t.cluster_id
               FROM track t LEFT JOIN artist a ON a.artist_id = t.artist_id
               ORDER BY t.track_id"""
        )
        return [dict(row) for row in rows]
