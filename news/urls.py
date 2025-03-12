from django.urls import path

from news.views import special_news_list,special_news_detail

app_name = 'news'

urlpatterns = [
    path('', special_news_list, name='news'),
    path('detail/<int:id>/', special_news_detail, name='special_news_detail'),  # Özel haber detay sayfası

]
