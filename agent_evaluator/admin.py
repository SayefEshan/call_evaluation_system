"""
Custom admin site with dashboard widgets
"""
from django.contrib import admin
from django.db.models import Avg, Count, Q
from django.utils import timezone
from datetime import timedelta
from unfold.admin import ModelAdmin
from unfold.sites import UnfoldAdminSite


class AgentEvaluatorAdminSite(UnfoldAdminSite):
    site_header = "Agent Evaluator"
    site_title = "Agent Evaluator Admin"
    index_title = "Dashboard"


admin_site = AgentEvaluatorAdminSite(name='agent_evaluator_admin')
