"""
ML Recommendation Service
Полный pipeline: Profile → Retrieval → Ranking → Top-10
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from src.ml.feature_store import FeatureStore
from src.ml.profile_engine import ProfileEngine, SessionProfile, LongTermProfile, UserProfile
from src.ml.retrieval_engine import RetrievalEngine
from src.ml.ranking_engine import RankingEngine, RankingConfig
from src.core.database import Database


@dataclass
class RecommendationResult:
    """Результат рекомендации"""
    tracks: List[Dict[str, Any]]
    user_profile: UserProfile
    session_profile: SessionProfile
    long_term_profile: LongTermProfile
    candidate_set: List[Dict[str, Any]]
    ranking_explanation: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'tracks': self.tracks,
            'profile': self.user_profile.to_dict(),
            'session_events': self.session_profile.event_count,
            'long_term_positive': self.long_term_profile.positive_count,
            'long_term_negative': self.long_term_profile.negative_count,
            'candidate_count': len(self.candidate_set),
            'ranking_explanation': self.ranking_explanation,
        }


class MLRecommendationService:
    """Сервис ML-рекомендаций"""
    
    def __init__(self, ranking_config: RankingConfig = None):
        self.feature_store = FeatureStore()
        self.profile_engine = ProfileEngine()
        self.retrieval_engine = RetrievalEngine(self.feature_store)
        self.ranking_engine = RankingEngine(ranking_config)
    
    async def generate_recommendations(
        self,
        user_id: int,
        session_id: Optional[int] = None,
        limit: int = 10
    ) -> RecommendationResult:
        """
        Сгенерировать персонализированные рекомендации.
        
        Pipeline:
        1. ProfileEngine → UserProfile
        2. RetrievalEngine → top-100
        3. RankingEngine → top-10
        """
        # 1. Профиль
        session_profile = await self.profile_engine.get_session_profile(user_id, session_id)
        long_term_profile = await self.profile_engine.get_long_term_profile(user_id)
        user_profile = UserProfile.combine(session_profile, long_term_profile)
        
        # Если профиль пуст - дефолтные рекомендации
        if user_profile.is_empty():
            return await self._get_default_recommendations(user_id, limit)
        
        # 2. Retrieval
        excluded = await self._get_excluded_tracks(user_id)
        candidates = await self.retrieval_engine.retrieve_with_metadata(
            user_profile.vector, excluded_track_ids=excluded, top_n=100
        )
        
        if not candidates:
            return await self._get_default_recommendations(user_id, limit)
        
        # 3. Ranking
        recently_played = await self._get_recently_played(user_id, limit=20)
        ranked, explanation = await self.ranking_engine.rank_with_explanation(
            candidates, session_profile, long_term_profile, user_id, recently_played, top_n=limit
        )
        
        return RecommendationResult(
            tracks=ranked,
            user_profile=user_profile,
            session_profile=session_profile,
            long_term_profile=long_term_profile,
            candidate_set=candidates,
            ranking_explanation=explanation
        )
    
    async def _get_excluded_tracks(self, user_id: int) -> List[int]:
        """Треки которые пользователь уже слушал"""
        rows = await Database.fetch(
            """SELECT DISTINCT track_id FROM interaction_event 
               WHERE user_id = $1 AND event_type IN ('play_complete', 'like', 'add_to_playlist')""",
            user_id
        )
        return [row['track_id'] for row in rows]
    
    async def _get_recently_played(self, user_id: int, limit: int = 20) -> List[int]:
        """Недавно прослушанные"""
        rows = await Database.fetch(
            """SELECT track_id FROM interaction_event 
               WHERE user_id = $1 AND event_type IN ('play_complete', 'play_start')
               ORDER BY timestamp DESC LIMIT $2""",
            user_id, limit
        )
        return [row['track_id'] for row in rows]
    
    async def _get_default_recommendations(self, user_id: int, limit: int) -> RecommendationResult:
        """Дефолтные рекомендации для новых пользователей"""
        rows = await Database.fetch(
            """SELECT track_id, title, artist_id, genre, audio_features FROM track 
               ORDER BY track_id LIMIT $1""",
            limit
        )
        
        tracks = [
            {
                'track_id': row['track_id'],
                'title': row['title'],
                'artist_id': row['artist_id'],
                'genre': row['genre'],
                'audio_features': row['audio_features'],
                'final_score': 0.5,
            }
            for row in rows
        ]
        
        session_profile = SessionProfile()
        long_term_profile = LongTermProfile()
        user_profile = UserProfile()
        
        return RecommendationResult(
            tracks=tracks,
            user_profile=user_profile,
            session_profile=session_profile,
            long_term_profile=long_term_profile,
            candidate_set=tracks,
            ranking_explanation={'default': True, 'reason': 'Empty user profile'}
        )
    
    async def get_recommendation_breakdown(self, user_id: int, session_id: Optional[int] = None) -> Dict[str, Any]:
        """Детальная информация для диагностики"""
        profile_breakdown = await self.profile_engine.get_profile_breakdown(user_id)
        excluded = await self._get_excluded_tracks(user_id)
        user_profile = await self.profile_engine.get_user_profile(user_id, session_id)
        
        if not user_profile.is_empty():
            candidates = await self.retrieval_engine.get_candidate_set_with_scores(
                user_profile.vector, excluded
            )
        else:
            candidates = {}
        
        return {
            'profile': profile_breakdown,
            'excluded_tracks_count': len(excluded),
            'candidate_set_size': len(candidates),
            'top_candidates': sorted(
                [{'track_id': k, 'score': v} for k, v in candidates.items()],
                key=lambda x: x['score'], reverse=True
            )[:20]
        }
    
    async def log_event(self, user_id: int, track_id: int, event_type: str, session_id: Optional[int] = None) -> None:
        """Записать событие"""
        await Database.execute(
            """INSERT INTO interaction_event (user_id, track_id, event_type, session_id)
               VALUES ($1, $2, $3, $4)""",
            user_id, track_id, event_type, session_id
        )
