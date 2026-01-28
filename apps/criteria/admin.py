from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import display
from .models import Criterion, EvaluationForm, FormCriterion


class FormCriterionInline(TabularInline):
    model = FormCriterion
    extra = 1
    ordering = ['order']
    tab = True


@admin.register(Criterion)
class CriterionAdmin(ModelAdmin):
    list_display = ['name', 'scoring_type', 'max_score', 'display_status', 'created_at']
    list_filter = ['scoring_type', 'is_active']
    search_fields = ['name', 'description', 'keywords']
    ordering = ['name']
    list_filter_submit = True
    
    @display(
        description="Status",
        ordering="is_active",
        label={
            True: "success",
            False: "danger",
        }
    )
    def display_status(self, obj):
        return obj.is_active


@admin.register(EvaluationForm)
class EvaluationFormAdmin(ModelAdmin):
    list_display = ['name', 'category', 'display_active', 'display_default', 'display_criteria_count', 'created_at']
    list_filter = ['is_active', 'is_default', 'category']
    search_fields = ['name', 'description']
    ordering = ['name']
    inlines = [FormCriterionInline]
    list_filter_submit = True
    
    @display(
        description="Active",
        ordering="is_active",
        label={
            True: "success",
            False: "danger", 
        }
    )
    def display_active(self, obj):
        return obj.is_active
    
    @display(
        description="Default",
        ordering="is_default",
        label={
            True: "info",
            False: "warning",
        }
    )
    def display_default(self, obj):
        return obj.is_default
    
    @display(description="Criteria")
    def display_criteria_count(self, obj):
        return obj.form_criteria.count()


@admin.register(FormCriterion)
class FormCriterionAdmin(ModelAdmin):
    list_display = ['form', 'criterion', 'weight', 'order', 'is_required']
    list_filter = ['form', 'is_required']
    ordering = ['form', 'order']
