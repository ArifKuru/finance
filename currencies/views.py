from django.shortcuts import render, get_object_or_404
import requests
# Create your views here.
from .models import Currency

def currency_list(request):
    currencies = Currency.objects.all()
    return render(request, 'currencies/currencies_list.html', {'currencies': currencies})

# Belirli bir döviz biriminin detay verilerini göster
def currency_detail(request, currency_id):
    # 1) Veritabanından döviz bilgilerini al
    currency = get_object_or_404(Currency, pk=currency_id)
    data = currency.data.all().order_by('-timestamp')  # Örnek: En son veriyi çekmek

    # 2) NewsAPI’den ilgili haberleri çek
    API_KEY = "f39348f2a326474bb320dde2945f867f"
    BASE_URL = "https://newsapi.org/v2/everything"
    params = {
        "q": currency.shortname + " Currency",         # Örnek: "EUR/USD" veya "Bitcoin" vb.
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": 10,
        "apiKey": API_KEY
    }

    response = requests.get(BASE_URL, params=params)
    if response.status_code == 200:
        news_data = response.json().get('articles', [])
    else:
        news_data = []

    # 3) Şablona verileri gönder
    context = {
        'currency': currency,
        'data': data,
        'news_articles': news_data,
    }
    return render(request, 'currencies/currency_detail.html',context)
