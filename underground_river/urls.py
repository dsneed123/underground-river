"""
URL configuration for underground_river project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.conf.urls.i18n import i18n_patterns
from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include('core.urls')),
    path('i18n/', include('django.conf.urls.i18n')),
]

# i18n patterns for main views
urlpatterns += i18n_patterns(
    path('', TemplateView.as_view(template_name='index.html'), name='home'),
    path('report/', TemplateView.as_view(template_name='report.html'), name='report'),
    path('about/', TemplateView.as_view(template_name='about.html'), name='about'),
    path('legal/', TemplateView.as_view(template_name='legal.html'), name='legal'),
    path('resources/', TemplateView.as_view(template_name='resources.html'), name='resources'),
    path('missing/', include('missing.urls')),
    prefix_default_language=False,
)

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
