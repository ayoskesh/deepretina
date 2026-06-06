from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from apps.users.page_views import login_page, upload_page, results_page, history_page, register_page
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),

    # API маршруты — будем добавлять по мере разработки
    path('api/users/', include('apps.users.urls')),
    path('api/images/', include('apps.images.urls')),
    path('api/analysis/', include('apps.analysis.urls')),
    path('api/reports/', include('apps.reports.urls')),
]

urlpatterns += [
    path('login/',            login_page),
    path('register/',         register_page),
    path('upload/',           upload_page),
    path('history/',          history_page),
    path('results/<int:analysis_id>/', results_page),
    path('', RedirectView.as_view(url='/login/', permanent=False)),
]

# В режиме разработки Django сам отдаёт медиафайлы (снимки, PDF)
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)




