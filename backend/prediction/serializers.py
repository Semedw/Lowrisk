from rest_framework import serializers


class PredictionInputSerializer(serializers.Serializer):
    user_id = serializers.CharField(max_length=128, required=False, default="anonymous")
    industry = serializers.CharField(max_length=64)
    employees = serializers.IntegerField(min_value=1)
    startup_age = serializers.FloatField(min_value=0.0)
    funding = serializers.FloatField(min_value=0.0)
    revenue = serializers.FloatField(min_value=0.0)
    marketing_expense = serializers.FloatField(min_value=0.0)
    market_size = serializers.ChoiceField(choices=["small", "medium", "large"])
    customer_retention = serializers.FloatField(min_value=0.0, max_value=1.0, required=False, default=0.5)
    founder_experience = serializers.FloatField(min_value=0.0, required=False, default=5.0)


class HealthScoreQuerySerializer(serializers.Serializer):
    industry = serializers.CharField(max_length=64)
    employees = serializers.IntegerField(min_value=1)
    startup_age = serializers.FloatField(min_value=0.0)
    funding = serializers.FloatField(min_value=0.0)
    revenue = serializers.FloatField(min_value=0.0)
    marketing_expense = serializers.FloatField(min_value=0.0)
    market_size = serializers.ChoiceField(choices=["small", "medium", "large"])
    customer_retention = serializers.FloatField(min_value=0.0, max_value=1.0)
    founder_experience = serializers.FloatField(min_value=0.0)


class ScenarioItemSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=64)
    overrides = serializers.DictField(child=serializers.FloatField(), allow_empty=False)


class ScenarioSerializer(serializers.Serializer):
    base = PredictionInputSerializer()
    scenarios = ScenarioItemSerializer(many=True)


class BenchmarkSerializer(serializers.Serializer):
    industry = serializers.CharField(max_length=64)
    employees = serializers.FloatField(min_value=0.0)
    funding = serializers.FloatField(min_value=0.0)
    revenue = serializers.FloatField(min_value=0.0)
    marketing_expense = serializers.FloatField(min_value=0.0)
    customer_retention = serializers.FloatField(min_value=0.0, max_value=1.0)
    founder_experience = serializers.FloatField(min_value=0.0)
    market_size = serializers.ChoiceField(choices=["small", "medium", "large"])


class RecommendationQuerySerializer(serializers.Serializer):
    user_id = serializers.CharField(max_length=128)


class HistoryCreateSerializer(PredictionInputSerializer):
    survival_probability = serializers.FloatField(min_value=0.0, max_value=1.0)
    risk_level = serializers.ChoiceField(choices=["High", "Medium", "Low"])
    health_score = serializers.IntegerField(min_value=0, max_value=100)
    top_risk_factors = serializers.ListField(child=serializers.CharField(), required=False, default=list)
    recommendations = serializers.ListField(child=serializers.CharField(), required=False, default=list)


class HistoryQuerySerializer(serializers.Serializer):
    user_id = serializers.CharField(max_length=128, required=False, default="anonymous")
