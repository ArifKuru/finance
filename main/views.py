from django.shortcuts import render

from authapp.decorators import email_verification_required


import requests


def home(request):
    return render(request, 'index.html')



# API Key (Kendi API anahtarınızı kullanın)
API_KEY = "f39348f2a326474bb320dde2945f867f"
NEWS_API_URL = "https://newsapi.org/v2/top-headlines"

@email_verification_required
def news_view(request):
    params = {
        "sources": "the-wall-street-journal",  # Sadece WSJ haberlerini çek
        "pageSize": 10,  # Her sayfada 10 sonuç
        "apiKey": API_KEY  # API anahtarı
    }

    response = requests.get(NEWS_API_URL, params=params)
    if response.status_code == 200:
        data = response.json()
        articles = data.get("articles", [])
    else:
        articles = []

    context = {
        "articles": articles
    }
    return render(request, "mains/news.html",context)