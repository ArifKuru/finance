# backtest/urls.py
from django.urls import path
from .views import home, run_backtest, export_strategy, upload_and_run

urlpatterns = [
    path('', home, name='backtest'),
    path('api/run/', run_backtest, name='run-backtest'),
    path('api/export-strategy/', export_strategy, name='export-strategy'),
    path('api/upload-run/', upload_and_run, name='upload-and-run'),
]
