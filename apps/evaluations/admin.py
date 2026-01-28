from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from .models import Evaluation, CriterionScore, EvaluationStatus


class CriterionScoreInline(TabularInline):
    model = CriterionScore
    extra = 0
    readonly_fields = ['criterion', 'score', 'max_score', 'ai_justification', 'evidence_quote']
    can_delete = False
    tab = True

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Evaluation)
class EvaluationAdmin(ModelAdmin):
    list_display = ['id', 'call', 'form', 'display_score', 'display_status', 'evaluated_at']
    list_filter = ['status', 'form', 'evaluated_at']
    search_fields = ['call__agent__name', 'call__agent__employee_id', 'overall_feedback']
    ordering = ['-created_at']
    list_filter_submit = True
    inlines = [CriterionScoreInline]
    date_hierarchy = 'created_at'
    
    @display(
        description="Score",
        ordering="total_score",
    )
    def display_score(self, obj):
        if obj.total_score:
            return f"{obj.total_score:.1f}%"
        return "-"
    
    @display(
        description="Status",
        ordering="status",
        label={
            EvaluationStatus.PENDING: "warning",
            EvaluationStatus.IN_PROGRESS: "info",
            EvaluationStatus.COMPLETED: "success",
            EvaluationStatus.REVIEWED: "success",
            EvaluationStatus.FAILED: "danger",
        }
    )
    def display_status(self, obj):
        return obj.status

    fieldsets = (
        ('Call Info', {
            'fields': ('call', 'form'),
            'classes': ['tab'],
        }),
        ('Evaluation Results', {
            'fields': ('total_score', 'overall_feedback', 'strengths', 'improvements', 'ai_model_used', 'status', 'evaluated_at'),
            'classes': ['tab'],
        }),
        ('Review', {
            'fields': ('reviewed_by', 'reviewed_at', 'reviewer_notes'),
            'classes': ['tab'],
        }),
    )


@admin.register(CriterionScore)
class CriterionScoreAdmin(ModelAdmin):
    list_display = ['evaluation', 'criterion', 'display_score', 'display_percentage']
    list_filter = ['criterion', 'evaluation__status']
    ordering = ['-evaluation__created_at']
    
    @display(description="Score")
    def display_score(self, obj):
        return f"{obj.score}/{obj.max_score}"
    
    @display(description="Percentage")
    def display_percentage(self, obj):
        return f"{obj.percentage:.0f}%"
