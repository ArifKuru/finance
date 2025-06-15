from django.urls import path
from . import views


app_name = "countries"

urlpatterns = [
    path('indicators/', views.map_dashboard, name='map_dashboard'),
    path('api/indicators/<str:indicator_name>/', views.get_indicator_data, name='get_indicator_data'),
    path("api/countries/", views.get_country_list, name="country-list"),
    path("<str:iso_code_3>/", views.country_detail, name="country-detail"),
    path("api/economic-events/<str:iso_code_3>/", views.economic_events_by_country, name="economic-events-by-country"),
    path("api/currencies/by-code/<str:code>/", views.filter_currencies_by_code, name="filter-currencies"),
    path("api/news/by-currency/<str:iso_code_3>/", views.general_news_by_currency, name="news-by-currency"),
path("api/posts/by-currency/<str:iso_code_3>/", views.posts_by_currency_country),
path('redirect/<str:iso_code>/', views.redirect_to_country_detail, name='country-redirect'),

]
