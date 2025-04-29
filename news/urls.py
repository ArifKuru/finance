from django.urls import path

from news.views import special_news_list, special_news_detail, generate_view, SpecialNewsAPI

app_name = 'news'

urlpatterns = [
    path('', special_news_list, name='news'),
    path('detail/<int:id>/', special_news_detail, name='special_news_detail'),  # Özel haber detay sayfası
    path("generate/", generate_view, name="generate"),
    path('api/special-news/', SpecialNewsAPI.as_view(), name='api_special_news'),

]
