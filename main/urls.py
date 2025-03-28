from django.urls import path
from .views import home,explore_view

urlpatterns = [
    path('', home, name='home'),  # Ana sayfa URL'si
    path('explore',explore_view, name='explore')
]
