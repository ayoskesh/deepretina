from django.urls import path
from .views import (
    AnalyzeView, AnalysisStatusView,
    HistoryView, FeedbackView,
    ModelVersionListView, ActivateModelView, AnalysisByIdView,
)

urlpatterns = [
    path('analyze/', AnalyzeView.as_view()),
    path('status/<int:oct_image_id>/', AnalysisStatusView.as_view()),
    path('history/', HistoryView.as_view()),
    path('feedback/', FeedbackView.as_view()),
    path('admin/models/', ModelVersionListView.as_view()),
    path('admin/models/<int:pk>/activate/', ActivateModelView.as_view()),
    path('status-by-analysis/<int:analysis_id>/', AnalysisByIdView.as_view()),
]