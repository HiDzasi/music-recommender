"""
Clustering Engine
K-means кластеризация + PCA/t-SNE для визуализации
"""
import numpy as np
from typing import Dict, Any, List, Tuple, Optional
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from src.ml.feature_store import FeatureStore
from src.core.database import Database


class ClusteringEngine:
    """K-means кластеризация треков"""
    
    def __init__(self):
        self.feature_store = FeatureStore()
        self._kmeans: Optional[KMeans] = None
        self._labels: Optional[np.ndarray] = None
    
    async def fit_kmeans(self, n_clusters: int = 5, random_state: int = 42) -> Dict[int, int]:
        """
        Выполнить K-means кластеризацию.
        
        Returns:
            Dict {track_id: cluster_id}
        """
        matrix, track_ids = await self.feature_store.get_feature_matrix()
        
        if len(matrix) < n_clusters:
            raise ValueError(f"Недостаточно треков для {n_clusters} кластеров")
        
        kmeans = KMeans(n_clusters=n_clusters, random_state=random_state, n_init=10)
        labels = kmeans.fit_predict(matrix)
        
        self._kmeans = kmeans
        self._labels = labels
        
        # Сохраняем cluster_id в БД
        for track_id, cluster_id in zip(track_ids, labels):
            await self.feature_store.update_cluster_id(track_id, int(cluster_id))
        
        return {track_id: int(label) for track_id, label in zip(track_ids, labels)}
    
    async def reduce_dimensions(
        self,
        method: str = 'pca',
        n_components: int = 2,
        n_clusters: int = 5
    ) -> Tuple[np.ndarray, Dict[int, int]]:
        """
        Снизить размерность для визуализации.
        
        Args:
            method: 'pca' или 'tsne'
            n_components: Количество компонент
            n_clusters: Количество кластеров
            
        Returns:
            (reduced_matrix, cluster_mapping)
        """
        matrix, track_ids = await self.feature_store.get_feature_matrix()
        
        if len(matrix) < 2:
            return np.array([]), {}
        
        if method == 'pca':
            reducer = PCA(n_components=n_components, random_state=42)
            reduced = reducer.fit_transform(matrix)
        elif method == 'tsne':
            perplexity = min(30, len(matrix) - 1)
            reducer = TSNE(n_components=n_components, random_state=42, perplexity=perplexity, n_iter=1000)
            reduced = reducer.fit_transform(matrix)
        else:
            raise ValueError(f"Unknown method: {method}")
        
        cluster_mapping = await self.fit_kmeans(n_clusters)
        
        return reduced, cluster_mapping
    
    async def get_cluster_statistics(self, cluster_mapping: Dict[int, int]) -> Dict[int, Dict[str, Any]]:
        """Статистика по кластерам"""
        clusters: Dict[int, List[int]] = {}
        for track_id, cluster_id in cluster_mapping.items():
            if cluster_id not in clusters:
                clusters[cluster_id] = []
            clusters[cluster_id].append(track_id)
        
        stats = {}
        for cluster_id, track_ids in clusters.items():
            placeholders = ','.join(f'${i}' for i in range(1, len(track_ids) + 1))
            rows = await Database.fetch(
                f"""SELECT genre, COUNT(*) as count FROM track 
                    WHERE track_id IN ({placeholders}) GROUP BY genre ORDER BY count DESC""",
                *track_ids
            )
            
            genres = {row['genre']: row['count'] for row in rows}
            top_genre = max(genres, key=genres.get) if genres else 'Unknown'
            
            stats[cluster_id] = {
                'size': len(track_ids),
                'top_genre': top_genre,
                'genres': genres,
                'track_ids': track_ids,
            }
        
        return stats
    
    async def get_track_cluster_info(self, track_id: int, cluster_mapping: Dict[int, int]) -> Dict[str, Any]:
        """Информация о кластере трека"""
        if track_id not in cluster_mapping:
            return {'error': 'Track not found'}
        
        cluster_id = cluster_mapping[track_id]
        stats = await self.get_cluster_statistics(cluster_mapping)
        cluster_stats = stats.get(cluster_id, {})
        
        track = await Database.fetchrow("SELECT * FROM track WHERE track_id = $1", track_id)
        
        return {
            'track_id': track_id,
            'track_title': track['title'] if track else 'Unknown',
            'cluster_id': cluster_id,
            'cluster_size': cluster_stats.get('size', 0),
            'cluster_top_genre': cluster_stats.get('top_genre', 'Unknown'),
        }
    
    def get_inertia(self) -> Optional[float]:
        """Инерция K-means"""
        return float(self._kmeans.inertia_) if self._kmeans else None
    
    async def get_elbow_data(self, max_clusters: int = 10) -> Dict[int, float]:
        """Данные для Elbow method"""
        matrix, _ = await self.feature_store.get_feature_matrix()
        
        if len(matrix) < 2:
            return {}
        
        inertias = {}
        for k in range(2, min(max_clusters + 1, len(matrix))):
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            kmeans.fit(matrix)
            inertias[k] = float(kmeans.inertia_)
        
        return inertias
