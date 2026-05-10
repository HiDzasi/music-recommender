"""
Ranking Engine
Rule-based ранжирование: Score = α×sim_session + β×sim_long − γ×repeatPenalty
"""
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from src.ml.feature_store import FeatureStore
from src.ml.profile_engine import SessionProfile, LongTermProfile
from src.core.database import Database


@dataclass
class RankingConfig:
    """Конфигурация ранжирования"""
    alpha: float = 0.5      # Вес session similarity
    beta: float = 0.3       # Вес long-term similarity
    gamma: float = 0.2      # Вес repeat penalty
    repeat_penalty_base: float = 0.1
    repeat_penalty_max: float = 0.5
    diversity_bonus: float = 0.1


class RankingEngine:
    """Rule-based ранжирование кандидатов"""
    
    def __init__(self, config: RankingConfig = None):
        self.config = config or RankingConfig()
        self.feature_store = FeatureStore()
    
    async def rank_candidates(
        self,
        candidates: List[Dict[str, Any]],
        session_profile: SessionProfile,
        long_term_profile: LongTermProfile,
        user_id: int,
        recently_played: List[int] = None
    ) -> List[Dict[str, Any]]:
        """Ранжировать кандидатов"""
        recently_played = recently_played or []
        ranked = []
        
        for candidate in candidates:
            track_id = candidate['track_id']
            
            track_vector = await self.feature_store.get_feature_vector(track_id)
            if not track_vector:
                continue
            
            # Similarity с сессионным профилем
            sim_session = 0.0
            if not session_profile.is_empty() and session_profile.vector:
                sim_session = self._cosine_similarity(session_profile.vector, track_vector)
            
            # Similarity с долгосрочным профилем
            sim_long = 0.0
            if not long_term_profile.is_empty() and long_term_profile.vector:
                sim_long = self._cosine_similarity(long_term_profile.vector, track_vector)
            
            # Penalty за повторы
            repeat_penalty = self._calc_repeat_penalty(track_id, recently_played)
            
            # Финальный score
            final_score = (
                self.config.alpha * sim_session +
                self.config.beta * sim_long -
                self.config.gamma * repeat_penalty
            )
            
            # Бонус за разнообразие
            diversity_bonus = self._calc_diversity_bonus(candidate, ranked)
            final_score += diversity_bonus
            
            candidate['final_score'] = final_score
            candidate['sim_session'] = sim_session
            candidate['sim_long_term'] = sim_long
            candidate['repeat_penalty'] = repeat_penalty
            candidate['diversity_bonus'] = diversity_bonus
            
            ranked.append(candidate)
        
        ranked.sort(key=lambda x: x['final_score'], reverse=True)
        return ranked
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        v1 = np.array(vec1)
        v2 = np.array(vec2)
        norm1 = np.linalg.norm(v1)
        norm2 = np.linalg.norm(v2)
        if norm1 == 0 or norm2 == 0:
            return 0.0
        return float(np.clip(np.dot(v1, v2) / (norm1 * norm2), -1.0, 1.0))
    
    def _calc_repeat_penalty(self, track_id: int, recently_played: List[int]) -> float:
        if track_id in recently_played:
            position = recently_played.index(track_id)
            penalty = self.config.repeat_penalty_base * (1.0 - position / max(len(recently_played), 1))
            return min(penalty, self.config.repeat_penalty_max)
        return 0.0
    
    def _calc_diversity_bonus(self, candidate: Dict[str, Any], ranked: List[Dict[str, Any]]) -> float:
        if not ranked:
            return 0.0
        
        candidate_genre = candidate.get('genre')
        if not candidate_genre:
            return 0.0
        
        existing_genres = {c.get('genre') for c in ranked[-5:] if c.get('genre')}
        
        if candidate_genre not in existing_genres:
            return self.config.diversity_bonus
        return 0.0
    
    async def rank_with_explanation(
        self,
        candidates: List[Dict[str, Any]],
        session_profile: SessionProfile,
        long_term_profile: LongTermProfile,
        user_id: int,
        recently_played: List[int] = None,
        top_n: int = 10
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Ранжировать с объяснением"""
        ranked = await self.rank_candidates(
            candidates, session_profile, long_term_profile, user_id, recently_played
        )
        
        explanation = {
            'config': {
                'alpha': self.config.alpha,
                'beta': self.config.beta,
                'gamma': self.config.gamma,
            },
            'profile_info': {
                'session_events': session_profile.event_count,
                'long_term_positive': long_term_profile.positive_count,
                'long_term_negative': long_term_profile.negative_count,
            },
            'top_10_breakdown': [
                {
                    'track_id': c['track_id'],
                    'title': c.get('title'),
                    'final_score': round(c['final_score'], 4),
                    'sim_session': round(c['sim_session'], 4),
                    'sim_long_term': round(c['sim_long_term'], 4),
                    'repeat_penalty': round(c['repeat_penalty'], 4),
                }
                for c in ranked[:top_n]
            ]
        }
        
        return ranked[:top_n], explanation
