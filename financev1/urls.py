"""
URL configuration for financev1 project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('auth/', include('authapp.urls')),  # Yeni app'i ana URL'lere ekle
    path('', include('main.urls')),  # Main app'in URL'lerini dahil et
    path('currencies/', include('currencies.urls')),  # Main app'in URL'lerini dahil et
    path('profile/', include('profileapp.urls')),  # Main app'in URL'lerini dahil et
    path('news/', include('news.urls')),  # Main app'in URL'lerini dahil et
    path('indicators/', include('indicators.urls')),  # Main app'in URL'lerini dahil et
    path('chat/', include('chat.urls')),  # Financev1 app'in URL'lerini dahil et
    path('asset/', include('crypto.urls')),  # Financev1 app'in URL'lerini dahil et
    path('community/',include('community.urls')),
    path('ckeditor/', include('ckeditor_uploader.urls')),
    path('countries/',include('countries.urls')),
    path('api/',include('api.urls')),
    path('backtest/',include('backtest.urls')),
    path('chart/',include('chart.urls')),
    path('models/', include('models.urls')),

              ]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
