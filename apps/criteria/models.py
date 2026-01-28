from django.db import models
from apps.agents.models import Category


class ScoringType(models.TextChoices):
    """Scoring type choices"""
    NUMERIC = 'numeric', 'Numeric (1-10)'
    RATING = 'rating', 'Rating (Poor/Fair/Good/Excellent)'
    BOOLEAN = 'boolean', 'Yes/No'


class Criterion(models.Model):
    """Individual evaluation criterion"""
    name = models.CharField(max_length=200)
    description = models.TextField(help_text="Detailed description of what to evaluate")
    scoring_type = models.CharField(
        max_length=20,
        choices=ScoringType.choices,
        default=ScoringType.NUMERIC
    )
    max_score = models.PositiveIntegerField(default=10)
    keywords = models.TextField(
        blank=True,
        help_text="Keywords to look for in transcript (comma-separated)"
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'Criteria'
        ordering = ['name']

    def __str__(self):
        return self.name


class EvaluationForm(models.Model):
    """Evaluation form template with multiple criteria"""
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='evaluation_forms',
        help_text="If set, this form is used for agents in this category"
    )
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(
        default=False,
        help_text="If true, this form is used when no category-specific form exists"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def total_weight(self):
        """Calculate total weight of all criteria"""
        return self.form_criteria.aggregate(
            total=models.Sum('weight')
        )['total'] or 0


class FormCriterion(models.Model):
    """Link between EvaluationForm and Criterion with weight"""
    form = models.ForeignKey(
        EvaluationForm,
        on_delete=models.CASCADE,
        related_name='form_criteria'
    )
    criterion = models.ForeignKey(
        Criterion,
        on_delete=models.CASCADE,
        related_name='form_links'
    )
    weight = models.PositiveIntegerField(
        default=1,
        help_text="Weight of this criterion in the overall score (higher = more important)"
    )
    order = models.PositiveIntegerField(default=0)
    is_required = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Form Criterion'
        verbose_name_plural = 'Form Criteria'
        ordering = ['order', 'criterion__name']
        unique_together = ['form', 'criterion']

    def __str__(self):
        return f"{self.form.name} - {self.criterion.name}"
