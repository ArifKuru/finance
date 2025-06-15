from django.urls import path
from .views import send_features_view

urlpatterns = [
    path('send-features/<str:symbol>/', send_features_view),
]
