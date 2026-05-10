"""
Audio Feature Extractor
Извлечение признаков из аудиофайлов через librosa
"""
import numpy as np
import librosa
from typing import Dict, Any, Optional
import json


class AudioFeatureExtractor:
    """Извлечение аудио признаков"""
    
    def __init__(self, sr: int = 22050, duration: Optional[int] = None):
        self.sr = sr
        self.duration = duration
    
    def extract_all_features(self, file_path: str) -> Dict[str, Any]:
        """
        Извлечь все признаки из аудиофайла.
        
        Args:
            file_path: Путь к аудиофайлу
            
        Returns:
            Dict с признаками
        """
        try:
            y, sr = librosa.load(file_path, sr=self.sr, duration=self.duration)
        except Exception as e:
            return {"error": str(e)}
        
        features = {}
        
        # 1. Базовые признаки
        tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
        features['tempo'] = float(tempo)
        
        rms = librosa.feature.rms(y=y)[0]
        features['loudness'] = float(np.mean(rms))
        features['loudness_std'] = float(np.std(rms))
        
        # 2. Спектральные признаки
        spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
        features['spectral_centroid_mean'] = float(np.mean(spectral_centroid))
        
        spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)[0]
        features['spectral_rolloff_mean'] = float(np.mean(spectral_rolloff))
        
        spectral_flatness = librosa.feature.spectral_flatness(y=y)[0]
        features['spectral_flatness_mean'] = float(np.mean(spectral_flatness))
        
        spectral_contrast = librosa.feature.spectral_contrast(y=y, sr=sr)
        features['spectral_contrast_mean'] = float(np.mean(spectral_contrast))
        
        # Высокие частоты
        S = np.abs(librosa.stft(y))
        high_freq_energy = np.mean(S[int(sr/4000):int(sr/200), :])
        features['high_freq_energy'] = float(high_freq_energy)
        
        # 3. MFCC (13 коэффициентов)
        mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13)
        for i, mfcc in enumerate(mfccs):
            features[f'mfcc_{i}'] = float(np.mean(mfcc))
            features[f'mfcc_{i}_std'] = float(np.std(mfcc))
        
        # 4. Хрома
        chroma = librosa.feature.chroma_stft(y=y, sr=sr)
        features['chroma_mean'] = float(np.mean(chroma))
        
        # Мажор/минор
        C = librosa.feature.chroma_cqt(y=y, sr=sr)
        major = np.mean(C[0]) + np.mean(C[4]) + np.mean(C[7])
        minor = np.mean(C[2]) + np.mean(C[5]) + np.mean(C[9])
        features['major_minor_ratio'] = float(major / (minor + 1e-10))
        
        # 5. Ритмические признаки
        onset_env = librosa.onset.onset_strength(y=y, sr=sr)
        features['onset_strength'] = float(np.mean(onset_env))
        
        tempo_confidence = 0.8  # Упрощённо
        features['tempo_confidence'] = tempo_confidence
        
        # 6. Перкуссия/Гармония
        y_harm, y_perc = librosa.effects.harmonic(y)
        features['percussion_energy'] = float(np.mean(librosa.feature.rms(y=y_perc)[0]))
        features['harmonic_energy_ratio'] = float(
            np.mean(librosa.feature.rms(y=y_harm)[0]) / (np.mean(librosa.feature.rms(y=y_perc)[0]) + 1e-10)
        )
        
        # 7. Динамика
        features['dynamic_range'] = float(np.max(rms) - np.min(rms))
        features['compression'] = float(np.std(rms) / (np.mean(rms) + 1e-10))
        
        # 8. Производные метрики (из STNO_Guz.docx)
        features.update(self._calculate_derivative_metrics(features))
        
        # 9. Вектор признаков для ML (21 компонента)
        features['feature_vector'] = self._create_feature_vector(features)
        
        return features
    
    def _calculate_derivative_metrics(self, features: Dict[str, Any]) -> Dict[str, float]:
        """Расчёт производных метрик по формулам STNO_Guz.docx"""
        metrics = {}
        
        # Danceability = 0.35×T + 0.50×P + 0.15×H
        T = min(features.get('tempo', 120) / 200, 1.0)
        P = features.get('spectral_flatness_mean', 0.5)
        H = features.get('harmonic_energy_ratio', 0.5)
        metrics['danceability'] = max(0.1, min(0.95, 0.35 * T + 0.50 * P + 0.15 * H))
        
        # Energy = 0.40×L + 0.25×P + 0.15×C + 0.10×T + 0.10×B
        L = features.get('loudness', 0.5)
        C = features.get('spectral_centroid_mean', 1000) / 5000
        B = features.get('onset_strength', 0.5)
        metrics['energy'] = max(0, min(1, 0.40 * L + 0.25 * P + 0.15 * C + 0.10 * T + 0.10 * B))
        
        # Valence = 0.60×M + 0.25×T + 0.15×H
        M = features.get('major_minor_ratio', 1.0) / 2
        metrics['valence'] = max(0, min(1, 0.60 * M + 0.25 * T + 0.15 * H))
        
        # Acousticness = 0.50×F + 0.30×H + 0.20×M1
        F = features.get('spectral_flatness_mean', 0.5)
        M1 = 1 - features.get('percussion_energy', 0.5)
        metrics['acousticness'] = max(0, min(1, 0.50 * F + 0.30 * H + 0.20 * M1))
        
        # Rhythmicity
        O = features.get('onset_strength', 0.5)
        S = features.get('tempo_confidence', 0.5)
        metrics['rhythmicity'] = max(0, min(1, 0.4 * O + 0.3 * S + 0.3 * P))
        
        # Brightness
        Cspec = features.get('spectral_centroid_mean', 1000) / 5000
        R = features.get('spectral_rolloff_mean', 5000) / 20000
        metrics['brightness'] = max(0, min(1, 0.5 * Cspec + 0.3 * R + 0.2 * features.get('high_freq_energy', 0.5)))
        
        # Aggressiveness
        D = features.get('dynamic_range', 0.5) / 0.1
        metrics['aggressiveness'] = max(0, min(1, 0.3 * T + 0.25 * D + 0.25 * P + 0.2 * C))
        
        # Liveness (упрощённо)
        metrics['liveness'] = features.get('compression', 0.5)
        
        return metrics
    
    def _create_feature_vector(self, features: Dict[str, Any]) -> list:
        """Создать вектор признаков для ML (21 компонента)"""
        vector = [
            features.get('tempo', 120) / 200,
            features.get('loudness', 0.5),
            features.get('spectral_centroid_mean', 1000) / 5000,
            features.get('spectral_rolloff_mean', 5000) / 20000,
            features.get('spectral_flatness_mean', 0.5),
            features.get('spectral_contrast_mean', 0.5),
            features.get('high_freq_energy', 0.5),
            features.get('mfcc_0', 0),
            features.get('mfcc_1', 0),
            features.get('mfcc_2', 0),
            features.get('mfcc_3', 0),
            features.get('mfcc_4', 0),
            features.get('mfcc_5', 0),
            features.get('mfcc_6', 0),
            features.get('mfcc_7', 0),
            features.get('mfcc_8', 0),
            features.get('mfcc_9', 0),
            features.get('mfcc_10', 0),
            features.get('mfcc_11', 0),
            features.get('chroma_mean', 0.5),
            features.get('major_minor_ratio', 1.0) / 2,
        ]
        return vector
    
    def save_features(self, file_path: str, features: Dict[str, Any]) -> None:
        """Сохранить признаки в JSON файл"""
        json_path = file_path + '.features.json'
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(features, f, indent=2, ensure_ascii=False)
