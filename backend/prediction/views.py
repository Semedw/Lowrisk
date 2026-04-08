from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import PredictionRecord
from .serializers import (
    BenchmarkSerializer,
    HealthScoreQuerySerializer,
    HistoryCreateSerializer,
    HistoryQuerySerializer,
    PredictionInputSerializer,
    RecommendationQuerySerializer,
    ScenarioSerializer,
)
from .services import (
    calculate_health_score,
    get_benchmark,
    get_industry_analysis,
    get_insights,
    predict_survival,
    run_scenarios,
)


class PredictAPIView(APIView):
    def post(self, request):
        serializer = PredictionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        user_id = payload.pop("user_id", "anonymous")
        prediction = predict_survival(payload)
        health = calculate_health_score(payload, prediction["survival_probability"])

        record = PredictionRecord.objects.create(
            user_id=user_id,
            **payload,
            survival_probability=prediction["survival_probability"],
            risk_level=prediction["risk_level"],
            top_risk_factors=prediction["top_risk_factors"],
            recommendations=prediction["recommendations"],
            business_parameters=payload,
            health_score=health["health_score"],
        )

        return Response(
            {
                **prediction,
                **health,
                "prediction_id": record.id,
            },
            status=status.HTTP_200_OK,
        )


class HistoryAPIView(APIView):
    def get(self, request):
        query = HistoryQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        user_id = query.validated_data["user_id"]
        history = PredictionRecord.objects.filter(user_id=user_id)[:50]
        payload = [
            {
                "id": item.id,
                "user_id": item.user_id,
                "industry": item.industry,
                "risk_level": item.risk_level,
                "survival_probability": item.survival_probability,
                "health_score": item.health_score,
                "created_at": item.created_at,
            }
            for item in history
        ]
        return Response(payload, status=status.HTTP_200_OK)

    def post(self, request):
        serializer = HistoryCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        user_id = payload.pop("user_id", "anonymous")
        record = PredictionRecord.objects.create(
            user_id=user_id,
            business_parameters={
                "industry": payload["industry"],
                "employees": payload["employees"],
                "startup_age": payload["startup_age"],
                "funding": payload["funding"],
                "revenue": payload["revenue"],
                "marketing_expense": payload["marketing_expense"],
                "market_size": payload["market_size"],
                "customer_retention": payload["customer_retention"],
                "founder_experience": payload["founder_experience"],
            },
            **payload,
        )
        return Response({"id": record.id}, status=status.HTTP_201_CREATED)


class InsightsAPIView(APIView):
    def get(self, request):
        return Response(get_insights(), status=status.HTTP_200_OK)


class HealthScoreAPIView(APIView):
    def get(self, request):
        serializer = HealthScoreQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        return Response(calculate_health_score(serializer.validated_data), status=status.HTTP_200_OK)


class ScenarioAPIView(APIView):
    def post(self, request):
        serializer = ScenarioSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        base = payload["base"]
        base.pop("user_id", None)
        results = run_scenarios(base, payload["scenarios"])
        return Response({"scenarios": results}, status=status.HTTP_200_OK)


class IndustryAnalysisAPIView(APIView):
    def get(self, request):
        return Response(get_industry_analysis(), status=status.HTTP_200_OK)


class BenchmarkAPIView(APIView):
    def post(self, request):
        serializer = BenchmarkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(get_benchmark(serializer.validated_data), status=status.HTTP_200_OK)


class RecommendationsAPIView(APIView):
    def get(self, request):
        serializer = RecommendationQuerySerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        user_id = serializer.validated_data["user_id"]
        latest = PredictionRecord.objects.filter(user_id=user_id).first()
        if latest is None:
            return Response(
                {"recommendations": [], "top_risk_factors": [], "message": "No predictions found for user."},
                status=status.HTTP_200_OK,
            )
        return Response(
            {
                "recommendations": latest.recommendations,
                "top_risk_factors": latest.top_risk_factors,
                "risk_level": latest.risk_level,
                "survival_probability": latest.survival_probability,
            },
            status=status.HTTP_200_OK,
        )
