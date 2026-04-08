from django.contrib import admin

from .models import PredictionRecord


@admin.register(PredictionRecord)
class PredictionRecordAdmin(admin.ModelAdmin):
    list_display = ("user_id", "industry", "risk_level", "survival_probability", "health_score", "created_at")
    search_fields = ("user_id", "industry", "risk_level")

# Register your models here.
