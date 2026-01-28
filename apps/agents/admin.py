from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import display
from .models import Category, Agent


@admin.register(Category)
class CategoryAdmin(ModelAdmin):
    list_display = ['name', 'is_active', 'display_agent_count', 'created_at']
    list_filter = ['is_active']
    search_fields = ['name', 'description']
    ordering = ['name']
    
    @display(description="Agents", ordering="agents__count")
    def display_agent_count(self, obj):
        count = obj.agents.count()
        return count


@admin.register(Agent)
class AgentAdmin(ModelAdmin):
    list_display = ['name', 'employee_id', 'category', 'display_status', 'created_at']
    list_filter = ['is_active', 'category']
    search_fields = ['name', 'employee_id', 'email']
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
