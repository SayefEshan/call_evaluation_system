"""
Speaker Diarization Service

Uses pyannote-audio to identify different speakers in audio.
First speaker is labeled as "Agent", second as "Customer".

NOTE: Requires HuggingFace token with access to pyannote models.
Get token at: https://huggingface.co/settings/tokens
Accept model license at: https://huggingface.co/pyannote/speaker-diarization
"""
import os
import logging
from pathlib import Path
from typing import List, Optional, Union
from django.conf import settings

from .models import DiarizationSegment, SpeakerLabel

logger = logging.getLogger(__name__)


class DiarizationService:
    """
    Speaker diarization service using pyannote-audio.
    
    Identifies when speakers change in audio and labels them:
    - First speaker detected: Agent
    - Second speaker: Customer
    - Additional speakers: Unknown
    """
    
    def __init__(self, hf_token: Optional[str] = None):
        """
        Initialize diarization service.
        
        Args:
            hf_token: HuggingFace access token. Defaults to HUGGINGFACE_TOKEN env var.
        """
        self.hf_token = hf_token or getattr(settings, 'HUGGINGFACE_TOKEN', '') or os.getenv('HUGGINGFACE_TOKEN', '')
        self._pipeline = None
        self._available = None
        
    @property
    def is_configured(self) -> bool:
        """Check if HuggingFace token is configured"""
        return bool(self.hf_token)
    
    @property
    def pipeline(self):
        """Lazy load the diarization pipeline"""
        if self._pipeline is None:
            self._load_pipeline()
        return self._pipeline
    
    def _load_pipeline(self):
        """Load the pyannote diarization pipeline"""
        if not self.is_configured:
            raise ValueError(
                "HuggingFace token not configured. "
                "Set HUGGINGFACE_TOKEN environment variable or pass to constructor."
            )
        
        try:
            from pyannote.audio import Pipeline
            
            logger.info("Loading pyannote speaker-diarization pipeline...")
            self._pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                token=self.hf_token  # New pyannote API uses 'token' instead of 'use_auth_token'
            )
            logger.info("Diarization pipeline loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load diarization pipeline: {e}")
            raise
    
    def diarize(
        self,
        audio_path: Union[str, Path],
        num_speakers: Optional[int] = None
    ) -> List[DiarizationSegment]:
        """
        Perform speaker diarization on audio file.
        
        Args:
            audio_path: Path to audio file
            num_speakers: Optional hint for number of speakers (usually 2 for calls)
            
        Returns:
            List of DiarizationSegment with speaker labels
        """
        audio_path = Path(audio_path)
        
        if not audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {audio_path}")
        
        logger.info(f"Diarizing: {audio_path}")
        
        try:
            # Pre-load audio with torchaudio to avoid torchcodec issues
            import torchaudio
            waveform, sample_rate = torchaudio.load(str(audio_path))
            audio_dict = {"waveform": waveform, "sample_rate": sample_rate}
            
            # Run diarization with pre-loaded audio
            result = self.pipeline(
                audio_dict,
                num_speakers=num_speakers or 2  # Assume 2 speakers for call center
            )

            
            # Extract segments and track speaker order
            segments = []
            speaker_order = {}  # Map speaker IDs to labels
            
            # Handle pyannote 4.0 API - DiarizeOutput has speaker_diarization attribute
            if hasattr(result, 'speaker_diarization'):
                diarization = result.speaker_diarization
            elif hasattr(result, 'annotation'):
                diarization = result.annotation
            else:
                diarization = result
            
            for turn, _, speaker_id in diarization.itertracks(yield_label=True):
                # Assign labels based on order of appearance
                if speaker_id not in speaker_order:
                    if len(speaker_order) == 0:
                        speaker_order[speaker_id] = SpeakerLabel.AGENT
                    elif len(speaker_order) == 1:
                        speaker_order[speaker_id] = SpeakerLabel.CUSTOMER
                    else:
                        speaker_order[speaker_id] = SpeakerLabel.UNKNOWN
                
                segment = DiarizationSegment(
                    start=turn.start,
                    end=turn.end,
                    speaker_id=speaker_id,
                    speaker_label=speaker_order[speaker_id]
                )
                segments.append(segment)
            
            logger.info(f"Diarization complete: {len(segments)} segments, {len(speaker_order)} speakers")
            return segments
            
        except Exception as e:
            logger.error(f"Diarization failed: {e}")
            raise
    
    def is_available(self) -> bool:
        """Check if pyannote is available and configured"""
        if self._available is not None:
            return self._available
            
        try:
            import pyannote.audio
            self._available = self.is_configured
        except ImportError:
            self._available = False
            
        return self._available


# Singleton instance
_diarization_service: Optional[DiarizationService] = None


def get_diarization_service(hf_token: Optional[str] = None) -> DiarizationService:
    """Get or create DiarizationService singleton"""
    global _diarization_service
    
    if _diarization_service is None:
        _diarization_service = DiarizationService(hf_token)
    
    return _diarization_service
