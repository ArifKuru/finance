# urls.py
from django.urls import path
from . import views

app_name = 'crypto'  # Namespace tanımlanması

urlpatterns = [
    path('fetch/<str:symbol>/', views.fetch_currency_data, name='fetch_currency_data'),
    path('all/', views.currency_list, name='currency_list'),
    path('stocks/all/', views.stock_list, name='stock_list'),
    path('indexes/all/', views.index_list, name='index_list'),
    path('detail/<int:currency_id>/', views.currency_detail, name='currency_detail'),
]
