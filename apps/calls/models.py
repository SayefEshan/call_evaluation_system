from django.db import models
from apps.agents.models import Agent


class CallStatus(models.TextChoices):
    """Call processing status"""
    PENDING = 'pending', 'Pending'
    TRANSCRIBING = 'transcribing', 'Transcribing'
    TRANSCRIBED = 'transcribed', 'Transcribed'
    EVALUATING = 'evaluating', 'Evaluating'
    COMPLETED = 'completed', 'Completed'
    FAILED = 'failed', 'Failed'


class CallRecord(models.Model):
    """Record of a call with audio and transcript"""
    agent = models.ForeignKey(
        Agent,
        on_delete=models.CASCADE,
        related_name='calls'
    )
    audio_file = models.FileField(
        upload_to='audio/%Y/%m/',
        blank=True,
        null=True,
        help_text="Original audio recording"
    )
    transcript = models.TextField(
        blank=True,
        help_text="Full transcript of the call"
    )
    transcript_with_speakers = models.JSONField(
        default=list,
        blank=True,
        help_text="Transcript with speaker labels and timestamps"
    )
    language = models.CharField(
        max_length=10,
        default='en',
        help_text="Detected language code"
    )
    duration_seconds = models.PositiveIntegerField(
        default=0,
        help_text="Call duration in seconds"
    )
    call_date = models.DateTimeField(
        help_text="When the call occurred"
    )
    status = models.CharField(
        max_length=20,
        choices=CallStatus.choices,
        default=CallStatus.PENDING
    )
    error_message = models.TextField(
        blank=True,
        help_text="Error message if processing failed"
    )
    external_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="ID from external system"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-call_date']

    def __str__(self):
        return f"Call {self.id} - {self.agent.name} ({self.call_date.strftime('%Y-%m-%d')})"

    @property
    def duration_formatted(self):
        """Return duration as MM:SS format"""
        minutes = self.duration_seconds // 60
        seconds = self.duration_seconds % 60
        return f"{minutes}:{seconds:02d}"
