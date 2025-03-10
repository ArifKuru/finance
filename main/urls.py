from django.urls import path
from .views import home, news_view

urlpatterns = [
    path('', home, name='home'),  # Ana sayfa URL'si
    path('news/', news_view, name='news'),  # Ana sayfa URL'si

]
