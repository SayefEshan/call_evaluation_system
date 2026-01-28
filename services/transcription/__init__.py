"""
Transcription Service Package

Provides audio transcription with optional speaker diarization.

Usage:
    from services.transcription import create_pipeline
    
    # Create pipeline
    pipeline = create_pipeline(whisper_model='small')
    
    # Transcribe audio
    result = pipeline.process('/path/to/audio.mp3')
    
    # Get formatted transcript
    print(result.formatted_transcript)
"""

from .models import TranscriptResult, TranscriptSegment, SpeakerLabel
from .whisper_service import WhisperService, get_whisper_service
from .diarization_service import DiarizationService, get_diarization_service
from .transcription_pipeline import TranscriptionPipeline, create_pipeline

__all__ = [
    # Data models
    'TranscriptResult',
    'TranscriptSegment',
    'SpeakerLabel',
    
    # Services
    'WhisperService',
    'get_whisper_service',
    'DiarizationService', 
    'get_diarization_service',
    
    # Pipeline
    'TranscriptionPipeline',
    'create_pipeline',
]
