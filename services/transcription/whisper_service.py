"""
Whisper Transcription Service

Provides audio transcription using OpenAI's Whisper model.
Supports multiple model sizes for flexibility between speed and accuracy.
"""
import os
import logging
from pathlib import Path
from typing import Optional, Union
from django.conf import settings

from .models import TranscriptResult, TranscriptSegment

logger = logging.getLogger(__name__)


class WhisperService:
    """
    Audio transcription service using OpenAI Whisper.
    
    Supports configurable model sizes:
    - tiny: Fastest, least accurate (~1GB VRAM)
    - base: Fast, basic accuracy (~1GB VRAM)  
    - small: Good balance (~2GB VRAM)
    - medium: Better accuracy (~5GB VRAM)
    - large-v3: Best accuracy (~10GB VRAM)
    """
    
    # Model sizes and their approximate requirements
    MODEL_SIZES = {
        'tiny': {'vram': '~1GB', 'speed': 'fastest'},
        'base': {'vram': '~1GB', 'speed': 'fast'},
        'small': {'vram': '~2GB', 'speed': 'moderate'},
        'medium': {'vram': '~5GB', 'speed': 'slow'},
        'large-v3': {'vram': '~10GB', 'speed': 'slowest'},
    }
    
    def __init__(self, model_name: Optional[str] = None):
        """
        Initialize Whisper service.
        
        Args:
            model_name: Whisper model size. Defaults to settings.WHISPER_MODEL
        """
        self.model_name = model_name or getattr(settings, 'WHISPER_MODEL', 'small')
        self._model = None
        logger.info(f"WhisperService initialized with model: {self.model_name}")
    
    @property
    def model(self):
        """Lazy load the model on first use"""
        if self._model is None:
            self._load_model()
        return self._model
    
    def _load_model(self):
        """Load the Whisper model"""
        try:
            import whisper
            logger.info(f"Loading Whisper model: {self.model_name}")
            self._model = whisper.load_model(self.model_name)
            logger.info(f"Whisper model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Whisper model: {e}")
            raise
    
    def transcribe(
        self,
        audio_path: Union[str, Path],
        language: Optional[str] = None,
        verbose: bool = False
    ) -> TranscriptResult:
        """
        Transcribe an audio file.
        
        Args:
            audio_path: Path to audio file (MP3, WAV, etc.)
            language: Optional language code (en, es, bn). Auto-detects if None.
            verbose: Whether to print progress
            
        Returns:
            TranscriptResult with segments and metadata
        """
        audio_path = Path(audio_path)
        
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        logger.info(f"Transcribing: {audio_path}")
        
        try:
            # Transcribe with word timestamps for better diarization alignment
            result = self.model.transcribe(
                str(audio_path),
                language=language,
                verbose=verbose,
                word_timestamps=True,
            )
            
            # Extract segments
            segments = []
            for seg in result.get('segments', []):
                segment = TranscriptSegment(
                    start=seg['start'],
                    end=seg['end'],
                    text=seg['text'].strip(),
                    confidence=seg.get('avg_logprob', 0.0),
                )
                segments.append(segment)
            
            # Build result
            transcript = TranscriptResult(
                segments=segments,
                language=result.get('language', 'en'),
                language_probability=1.0,  # Whisper doesn't provide this directly
                duration_seconds=segments[-1].end if segments else 0.0,
                model_used=self.model_name,
            )
            
            logger.info(
                f"Transcription complete: {len(segments)} segments, "
                f"language={transcript.language}, "
                f"duration={transcript.duration_seconds:.1f}s"
            )
            
            return transcript
            
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise
    
    def is_available(self) -> bool:
        """Check if Whisper is available"""
        try:
            import whisper
            return True
        except ImportError:
            return False
    
    @classmethod
    def get_available_models(cls) -> list:
        """Get list of available model sizes"""
        return list(cls.MODEL_SIZES.keys())


# Singleton instance for reuse
_whisper_service: Optional[WhisperService] = None


def get_whisper_service(model_name: Optional[str] = None) -> WhisperService:
    """
    Get or create WhisperService singleton.
    
    Args:
        model_name: Optional model name override
        
    Returns:
        WhisperService instance
    """
    global _whisper_service
    
    if _whisper_service is None or (model_name and _whisper_service.model_name != model_name):
        _whisper_service = WhisperService(model_name)
    
    return _whisper_service
