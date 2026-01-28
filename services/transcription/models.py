"""
Data models for transcription service
"""
from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum


class SpeakerLabel(str, Enum):
    """Speaker identification labels"""
    AGENT = "Agent"
    CUSTOMER = "Customer"
    UNKNOWN = "Unknown"


@dataclass
class TranscriptSegment:
    """A segment of transcribed audio with timing"""
    start: float  # Start time in seconds
    end: float    # End time in seconds
    text: str     # Transcribed text
    speaker: Optional[SpeakerLabel] = None
    confidence: float = 1.0
    
    @property
    def duration(self) -> float:
        return self.end - self.start
    
    def to_dict(self) -> dict:
        return {
            "start": self.start,
            "end": self.end,
            "text": self.text,
            "speaker": self.speaker.value if self.speaker else None,
            "confidence": self.confidence,
        }
    
    def format_timestamp(self) -> str:
        """Format as [MM:SS-MM:SS]"""
        start_min, start_sec = divmod(int(self.start), 60)
        end_min, end_sec = divmod(int(self.end), 60)
        return f"[{start_min:02d}:{start_sec:02d}-{end_min:02d}:{end_sec:02d}]"
    
    def __str__(self) -> str:
        speaker = self.speaker.value if self.speaker else "Unknown"
        return f'{self.format_timestamp()} {speaker}: "{self.text}"'


@dataclass
class TranscriptResult:
    """Complete transcription result"""
    segments: List[TranscriptSegment] = field(default_factory=list)
    language: str = "en"
    language_probability: float = 1.0
    duration_seconds: float = 0.0
    model_used: str = ""
    
    @property
    def full_text(self) -> str:
        """Get full transcript as plain text"""
        return " ".join(seg.text for seg in self.segments)
    
    @property
    def formatted_transcript(self) -> str:
        """Get transcript with speaker labels and timestamps"""
        return "\n".join(str(seg) for seg in self.segments)
    
    def to_dict(self) -> dict:
        return {
            "segments": [seg.to_dict() for seg in self.segments],
            "language": self.language,
            "language_probability": self.language_probability,
            "duration_seconds": self.duration_seconds,
            "model_used": self.model_used,
            "full_text": self.full_text,
        }
    
    def to_json_segments(self) -> list:
        """Return segments as JSON-serializable list for DB storage"""
        return [seg.to_dict() for seg in self.segments]


@dataclass 
class DiarizationSegment:
    """A speaker diarization segment"""
    start: float
    end: float
    speaker_id: str  # e.g., "SPEAKER_00", "SPEAKER_01"
    speaker_label: Optional[SpeakerLabel] = None
    
    @property
    def duration(self) -> float:
        return self.end - self.start
