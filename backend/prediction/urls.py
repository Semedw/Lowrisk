from django.urls import path

from .views import (
    BenchmarkAPIView,
    HealthScoreAPIView,
    HistoryAPIView,
    IndustryAnalysisAPIView,
    InsightsAPIView,
    PredictAPIView,
    RecommendationsAPIView,
    ScenarioAPIView,
)

urlpatterns = [
    path("predict/", PredictAPIView.as_view(), name="predict"),
    path("history/", HistoryAPIView.as_view(), name="history"),
    path("insights/", InsightsAPIView.as_view(), name="insights"),
    path("health-score/", HealthScoreAPIView.as_view(), name="health-score"),
    path("scenario/", ScenarioAPIView.as_view(), name="scenario"),
    path("industry-analysis/", IndustryAnalysisAPIView.as_view(), name="industry-analysis"),
    path("benchmark/", BenchmarkAPIView.as_view(), name="benchmark"),
    path("recommendations/", RecommendationsAPIView.as_view(), name="recommendations"),
]
