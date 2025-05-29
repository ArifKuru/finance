from django.urls import path
from . import views

urlpatterns = [
    path('',      views.index,      name='chart-index'),
    path('data/', views.chart_data, name='chart-data'),
]
