# urls.py
from django.urls import path
from . import views

app_name = 'currencies'  # Namespace tanımlanması

urlpatterns = [
    path('all/', views.currency_list, name='currency_list'),
    path('detail/<int:currency_id>/', views.currency_detail, name='currency_detail'),

]
