from django.urls import path
from .views import DownloadPDFView

urlpatterns = [
    path('download/<int:analysis_id>/', DownloadPDFView.as_view()),
]