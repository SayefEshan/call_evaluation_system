from django.db import models
from django.contrib.auth import get_user_model
from apps.calls.models import CallRecord
from apps.criteria.models import EvaluationForm, Criterion

User = get_user_model()


class EvaluationStatus(models.TextChoices):
    """Evaluation status"""
    PENDING = 'pending', 'Pending'
    IN_PROGRESS = 'in_progress', 'In Progress'
    COMPLETED = 'completed', 'Completed'
    REVIEWED = 'reviewed', 'Reviewed'
    FAILED = 'failed', 'Failed'


class Evaluation(models.Model):
    """AI-generated evaluation of a call"""
    call = models.ForeignKey(
        CallRecord,
        on_delete=models.CASCADE,
        related_name='evaluations'
    )
    form = models.ForeignKey(
        EvaluationForm,
        on_delete=models.CASCADE,
        related_name='evaluations'
    )
    total_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Overall score (0-100)"
    )
    overall_feedback = models.TextField(
        blank=True,
        help_text="AI-generated overall feedback"
    )
    strengths = models.TextField(
        blank=True,
        help_text="Key strengths identified"
    )
    improvements = models.TextField(
        blank=True,
        help_text="Areas for improvement"
    )
    status = models.CharField(
        max_length=20,
        choices=EvaluationStatus.choices,
        default=EvaluationStatus.PENDING
    )
    evaluated_at = models.DateTimeField(
        null=True,
        blank=True
    )
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_evaluations'
    )
    reviewed_at = models.DateTimeField(
        null=True,
        blank=True
    )
    reviewer_notes = models.TextField(
        blank=True,
        help_text="Notes from the reviewer"
    )
    ai_model_used = models.CharField(
        max_length=100,
        blank=True,
        help_text="Name of the AI model used for evaluation"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Evaluation {self.id} - {self.call}"


class CriterionScore(models.Model):
    """Score for individual criterion in an evaluation"""
    evaluation = models.ForeignKey(
        Evaluation,
        on_delete=models.CASCADE,
        related_name='criterion_scores'
    )
    criterion = models.ForeignKey(
        Criterion,
        on_delete=models.CASCADE,
        related_name='scores'
    )
    score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Score for this criterion"
    )
    max_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Maximum possible score"
    )
    ai_justification = models.TextField(
        blank=True,
        help_text="AI's reasoning for this score"
    )
    evidence_quote = models.TextField(
        blank=True,
        help_text="Quote from transcript as evidence"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['criterion__name']
        unique_together = ['evaluation', 'criterion']

    def __str__(self):
        return f"{self.criterion.name}: {self.score}/{self.max_score}"

    @property
    def percentage(self):
        """Return score as percentage"""
        if self.max_score and self.max_score > 0:
            return (self.score / self.max_score) * 100
        return 0
