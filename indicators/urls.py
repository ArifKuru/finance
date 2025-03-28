# urls.py
from django.urls import path
from . import views
from .views import signal_view

app_name = 'indicators'  # Namespace tanımlanması

urlpatterns = [
    path('api/signals/', signal_view, name='signal_view'),
]
