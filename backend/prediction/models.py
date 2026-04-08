from django.db import models


class PredictionRecord(models.Model):
    user_id = models.CharField(max_length=128, default="anonymous", db_index=True)
    industry = models.CharField(max_length=64)
    employees = models.IntegerField()
    startup_age = models.FloatField()
    funding = models.FloatField()
    revenue = models.FloatField()
    marketing_expense = models.FloatField()
    market_size = models.CharField(max_length=16)
    customer_retention = models.FloatField()
    founder_experience = models.FloatField()
    survival_probability = models.FloatField()
    risk_level = models.CharField(max_length=16)
    top_risk_factors = models.JSONField(default=list)
    recommendations = models.JSONField(default=list)
    business_parameters = models.JSONField(default=dict)
    health_score = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
