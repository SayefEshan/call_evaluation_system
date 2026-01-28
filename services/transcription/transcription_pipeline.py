"""
Transcription Pipeline

Combines Whisper transcription with speaker diarization to produce
labeled transcripts with speaker identification.
"""
import logging
from pathlib import Path
from typing import Optional, Union

from .models import TranscriptResult, TranscriptSegment, SpeakerLabel
from .whisper_service import WhisperService, get_whisper_service
from .diarization_service import DiarizationService, get_diarization_service

logger = logging.getLogger(__name__)


class TranscriptionPipeline:
    """
    Complete transcription pipeline that:
    1. Transcribes audio using Whisper
    2. Optionally adds speaker labels using pyannote diarization
    3. Merges results into labeled transcript
    """
    
    def __init__(
        self,
        whisper_model: Optional[str] = None,
        enable_diarization: bool = True,
        hf_token: Optional[str] = None
    ):
        """
        Initialize transcription pipeline.
        
        Args:
            whisper_model: Whisper model size (tiny/base/small/medium/large-v3)
            enable_diarization: Whether to use speaker diarization
            hf_token: HuggingFace token for diarization
        """
        self.whisper_service = get_whisper_service(whisper_model)
        self.enable_diarization = enable_diarization
        self.hf_token = hf_token
        self._diarization_service: Optional[DiarizationService] = None
    
    @property
    def diarization_service(self) -> Optional[DiarizationService]:
        """Get diarization service if enabled and available"""
        if not self.enable_diarization:
            return None
            
        if self._diarization_service is None:
            service = get_diarization_service(self.hf_token)
            if service.is_available():
                self._diarization_service = service
            else:
                logger.warning("Diarization not available - proceeding without speaker labels")
                
        return self._diarization_service
    
    def process(
        self,
        audio_path: Union[str, Path],
        language: Optional[str] = None
    ) -> TranscriptResult:
        """
        Process audio file through complete pipeline.
        
        Args:
            audio_path: Path to audio file
            language: Optional language hint (auto-detects if None)
            
        Returns:
            TranscriptResult with segments and speaker labels
        """
        audio_path = Path(audio_path)
        logger.info(f"Processing audio: {audio_path}")
        
        # Step 1: Transcribe with Whisper
        transcript = self.whisper_service.transcribe(audio_path, language=language)
        
        # Step 2: Add speaker labels if diarization is available
        if self.diarization_service and self.diarization_service.is_available():
            try:
                transcript = self._add_speaker_labels(audio_path, transcript)
            except Exception as e:
                logger.warning(f"Diarization failed, continuing without speaker labels: {e}")
        else:
            logger.info("Diarization not available - transcript without speaker labels")
        
        return transcript
    
    def _add_speaker_labels(
        self,
        audio_path: Path,
        transcript: TranscriptResult
    ) -> TranscriptResult:
        """
        Add speaker labels to transcript segments using diarization.
        
        Uses timestamp alignment to match transcript segments with speaker turns.
        """
        # Run diarization
        diarization_segments = self.diarization_service.diarize(audio_path)
        
        # Assign speakers to transcript segments based on overlap
        for segment in transcript.segments:
            segment.speaker = self._find_speaker_for_segment(
                segment, diarization_segments
            )
        
        return transcript
    
    def _find_speaker_for_segment(
        self,
        segment: TranscriptSegment,
        diarization_segments: list
    ) -> SpeakerLabel:
        """
        Find the most likely speaker for a transcript segment.
        
        Uses maximum overlap heuristic.
        """
        best_overlap = 0.0
        best_speaker = SpeakerLabel.UNKNOWN
        
        seg_start = segment.start
        seg_end = segment.end
        
        for diar_seg in diarization_segments:
            # Calculate overlap
            overlap_start = max(seg_start, diar_seg.start)
            overlap_end = min(seg_end, diar_seg.end)
            overlap = max(0, overlap_end - overlap_start)
            
            if overlap > best_overlap:
                best_overlap = overlap
                best_speaker = diar_seg.speaker_label or SpeakerLabel.UNKNOWN
        
        return best_speaker
    
    def transcribe_only(
        self,
        audio_path: Union[str, Path],
        language: Optional[str] = None
    ) -> TranscriptResult:
        """
        Transcribe without diarization.
        
        Useful when diarization is not needed or not available.
        """
        return self.whisper_service.transcribe(audio_path, language=language)


# Factory function for easy access
def create_pipeline(
    whisper_model: Optional[str] = None,
    enable_diarization: bool = True,
    hf_token: Optional[str] = None
) -> TranscriptionPipeline:
    """
    Create a transcription pipeline with given configuration.
    
    Args:
        whisper_model: Model size (defaults to settings.WHISPER_MODEL)
        enable_diarization: Whether to enable speaker diarization
        hf_token: HuggingFace token for diarization
        
    Returns:
        Configured TranscriptionPipeline
    """
    return TranscriptionPipeline(
        whisper_model=whisper_model,
        enable_diarization=enable_diarization,
        hf_token=hf_token
    )
