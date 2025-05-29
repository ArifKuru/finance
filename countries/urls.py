from django.urls import path
from . import views

urlpatterns = [
    path('indicators/', views.map_dashboard, name='map_dashboard'),
    path('api/indicators/<str:indicator_name>/', views.get_indicator_data, name='get_indicator_data'),
]
