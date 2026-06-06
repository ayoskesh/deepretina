from django.urls import path
from .views import UploadOCTView

urlpatterns = [
    path('upload/', UploadOCTView.as_view()),
]