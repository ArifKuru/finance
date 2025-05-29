from django.shortcuts import render

from authapp.decorators import email_verification_required


import requests

from community.models import Post, PostImage, Tag, Comment
from news.models import SpecialNews
from news.views import fetch_and_store_general_news, fetch_and_store_special_news

@email_verification_required
def home(request):
    posts = Post.objects.all().order_by('-created_at')[:3]  # sadece son 3 post
    articles=get_news(3)
    context = {
        "articles": articles,
        "posts":posts
    }
    return render(request, 'index.html',context)

# API Key (Kendi API anahtarınızı kullanın)
API_KEY = "f39348f2a326474bb320dde2945f867f"
NEWS_API_URL = "https://newsapi.org/v2/top-headlines"

@email_verification_required
def news_view(request):
    articles = get_news(10)
    context = {
        "articles": articles
    }
    return render(request, "mains/news.html",context)


def get_news(count=10):
    news_list = SpecialNews.objects.all().order_by('-date')[:count]  # En yeni haberlerden sadece 'count' kadar al

    return list(news_list.values())  # queryset'i dict listesine dönüştür


@email_verification_required
def explore_view(request):
    return render(request, "mains/explore.html")