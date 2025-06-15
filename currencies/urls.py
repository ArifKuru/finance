# urls.py
from django.urls import path
from . import views

app_name = 'currencies'  # Namespace tanımlanması

urlpatterns = [
    path('all/', views.currency_list, name='currency_list'),
    path("api/currencies/",views.currencies_api, name="currencies_api"),
    path('detail/<int:currency_id>/', views.currency_detail, name='currency_detail'),
    path('fetch/<str:symbol>/', views.fetch_currency_data, name='fetch_currency_data'),
    path('fetch-currencies/', views.fetch_and_store_currencies, name='fetch_currencies'),
]
