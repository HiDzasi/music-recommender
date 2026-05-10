"""
Profile Engine
Расчёт профиля пользователя на основе событий

UserProfile = 0.7 × SessionProfile + 0.3 × LongTermProfile
"""
import numpy as np
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from src.core.database import Database
from src.ml.feature_store import FeatureStore


@dataclass
class SessionProfile:
    """Сессионный профиль на основе событий текущей сессии"""
    vector: List[float] = field(default_factory=list)
    event_count: int = 0
    event_weights: Dict[str, int] = field(default_factory=dict)
    
    EVENT_WEIGHTS = {
        'play_complete': 1.0,
        'play_start': 0.5,
        'like': 2.0,
        'add_to_playlist': 1.5,
        'skip': -0.5,
        'dislike': -1.0,
    }
    
    @classmethod
    async def from_events(cls, user_id: int, session_id: Optional[int] = None) -> "SessionProfile":
        """Построить сессионный профиль из событий"""
        feature_store = FeatureStore()
        
        if session_id:
            events = await Database.fetch(
                """SELECT track_id, event_type FROM interaction_event 
                   WHERE user_id = $1 AND session_id = $2
                   ORDER BY timestamp DESC""",
                user_id, session_id
            )
        else:
            events = await Database.fetch(
                """SELECT track_id, event_type FROM interaction_event 
                   WHERE user_id = $1 ORDER BY timestamp DESC LIMIT 50""",
                user_id
            )
        
        if not events:
            return cls(vector=[], event_count=0)
        
        weighted_sum = None
        event_count = 0
        event_type_counts = {}
        
        for event in events:
            track_id = event['track_id']
            event_type = event['event_type']
            
            vector = await feature_store.get_feature_vector(track_id)
            if not vector:
                continue
            
            weight = cls.EVENT_WEIGHTS.get(event_type, 0.5)
            if weight <= 0:
                continue
            
            v = np.array(vector) * weight
            
            if weighted_sum is None:
                weighted_sum = v
            else:
                weighted_sum += v
            
            event_count += 1
            event_type_counts[event_type] = event_type_counts.get(event_type, 0) + 1
        
        if weighted_sum is None or event_count == 0:
            return cls(vector=[], event_count=0)
        
        vector = (weighted_sum / event_count).tolist()
        
        return cls(vector=vector, event_count=event_count, event_weights=event_type_counts)
    
    def is_empty(self) -> bool:
        return len(self.vector) == 0


@dataclass
class LongTermProfile:
    """Долгосрочный профиль: Σ(positive) − Σ(negative)"""
    vector: List[float] = field(default_factory=list)
    positive_count: int = 0
    negative_count: int = 0
    
    POSITIVE_EVENTS = {'like', 'add_to_playlist', 'play_complete'}
    NEGATIVE_EVENTS = {'skip', 'dislike'}
    
    @classmethod
    async def from_history(cls, user_id: int, limit: int = 200) -> "LongTermProfile":
        """Построить долгосрочный профиль из истории"""
        feature_store = FeatureStore()
        
        events = await Database.fetch(
            """SELECT track_id, event_type FROM interaction_event 
               WHERE user_id = $1 ORDER BY timestamp DESC LIMIT $2""",
            user_id, limit
        )
        
        if not events:
            return cls(vector=[], positive_count=0, negative_count=0)
        
        positive_vectors = []
        negative_vectors = []
        
        for event in events:
            track_id = event['track_id']
            event_type = event['event_type']
            
            vector = await feature_store.get_feature_vector(track_id)
            if not vector:
                continue
            
            if event_type in cls.POSITIVE_EVENTS:
                positive_vectors.append(np.array(vector))
            elif event_type in cls.NEGATIVE_EVENTS:
                negative_vectors.append(np.array(vector))
        
        positive_count = len(positive_vectors)
        negative_count = len(negative_vectors)
        
        if positive_count == 0 and negative_count == 0:
            return cls(vector=[], positive_count=0, negative_count=0)
        
        if positive_vectors:
            positive_sum = sum(positive_vectors) / positive_count
        else:
            positive_sum = np.zeros(21)
        
        if negative_vectors:
            negative_sum = sum(negative_vectors) / negative_count
        else:
            negative_sum = np.zeros(21)
        
        vector = (positive_sum - negative_sum).tolist()
        
        return cls(vector=vector, positive_count=positive_count, negative_count=negative_count)
    
    def is_empty(self) -> bool:
        return len(self.vector) == 0


@dataclass
class UserProfile:
    """Итоговый профиль: 0.7 × Session + 0.3 × LongTerm"""
    vector: List[float] = field(default_factory=list)
    session_profile: Optional[SessionProfile] = None
    long_term_profile: Optional[LongTermProfile] = None
    
    SESSION_WEIGHT = 0.7
    LONG_TERM_WEIGHT = 0.3
    
    @classmethod
    def combine(cls, session: SessionProfile, long_term: LongTermProfile) -> "UserProfile":
        """Комбинировать профили"""
        if session.is_empty() and long_term.is_empty():
            return cls(vector=[])
        
        if session.is_empty():
            return cls(vector=long_term.vector, session_profile=session, long_term_profile=long_term)
        
        if long_term.is_empty():
            return cls(vector=session.vector, session_profile=session, long_term_profile=long_term)
        
        session_vec = np.array(session.vector)
        long_term_vec = np.array(long_term.vector)
        
        max_len = max(len(session_vec), len(long_term_vec))
        
        if len(session_vec) < max_len:
            session_vec = np.pad(session_vec, (0, max_len - len(session_vec)))
        if len(long_term_vec) < max_len:
            long_term_vec = np.pad(long_term_vec, (0, max_len - len(long_term_vec)))
        
        combined = (cls.SESSION_WEIGHT * session_vec + cls.LONG_TERM_WEIGHT * long_term_vec).tolist()
        
        return cls(vector=combined, session_profile=session, long_term_profile=long_term)
    
    def is_empty(self) -> bool:
        return len(self.vector) == 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'vector': self.vector,
            'session_count': self.session_profile.event_count if self.session_profile else 0,
            'positive_count': self.long_term_profile.positive_count if self.long_term_profile else 0,
            'negative_count': self.long_term_profile.negative_count if self.long_term_profile else 0,
        }


class ProfileEngine:
    """Движок управления профилями"""
    
    def __init__(self):
        self.feature_store = FeatureStore()
    
    async def get_user_profile(self, user_id: int, session_id: Optional[int] = None) -> UserProfile:
        """Получить итоговый профиль"""
        session = await SessionProfile.from_events(user_id, session_id)
        long_term = await LongTermProfile.from_history(user_id)
        return UserProfile.combine(session, long_term)
    
    async def get_session_profile(self, user_id: int, session_id: Optional[int] = None) -> SessionProfile:
        return await SessionProfile.from_events(user_id, session_id)
    
    async def get_long_term_profile(self, user_id: int, limit: int = 200) -> LongTermProfile:
        return await LongTermProfile.from_history(user_id, limit)
    
    async def log_event(self, user_id: int, track_id: int, event_type: str, session_id: Optional[int] = None) -> None:
        """Записать событие"""
        await Database.execute(
            """INSERT INTO interaction_event (user_id, track_id, event_type, session_id)
               VALUES ($1, $2, $3, $4)""",
            user_id, track_id, event_type, session_id
        )
    
    async def get_profile_breakdown(self, user_id: int) -> Dict[str, Any]:
        """Детальная информация о профиле"""
        session = await self.get_session_profile(user_id)
        long_term = await self.get_long_term_profile(user_id)
        combined = UserProfile.combine(session, long_term)
        
        return {
            'session_profile': {
                'vector': session.vector,
                'event_count': session.event_count,
                'event_weights': session.event_weights,
            },
            'long_term_profile': {
                'vector': long_term.vector,
                'positive_count': long_term.positive_count,
                'negative_count': long_term.negative_count,
            },
            'combined_profile': {
                'vector': combined.vector,
                'session_weight': UserProfile.SESSION_WEIGHT,
                'long_term_weight': UserProfile.LONG_TERM_WEIGHT,
            }
        }
