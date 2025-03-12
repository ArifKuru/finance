import requests
from django.utils.dateparse import parse_datetime
from django.shortcuts import render, get_object_or_404
from news.models import SpecialNews, GeneralNews  # Uygulama adını değiştir
from authapp.decorators import email_verification_required

API_URL = "http://financialmodelingprep.com/stable/fmp-articles?apikey=cw7MEZ8NYCL8fZeBrcmkmRsS9CmYhmcR"

API_ENDPOINTS = {
    "general": "https://financialmodelingprep.com/stable/news/general-latest?apikey=cw7MEZ8NYCL8fZeBrcmkmRsS9CmYhmcR",
    "stocks": "https://financialmodelingprep.com/stable/news/stock-latest?apikey=cw7MEZ8NYCL8fZeBrcmkmRsS9CmYhmcR",
    "crypto": "https://financialmodelingprep.com/stable/news/crypto-latest?apikey=cw7MEZ8NYCL8fZeBrcmkmRsS9CmYhmcR",
    "forex": "https://financialmodelingprep.com/stable/news/forex-latest?apikey=cw7MEZ8NYCL8fZeBrcmkmRsS9CmYhmcR",
}
def fetch_and_store_special_news():
    response = requests.get(API_URL)

    if response.status_code == 200:
        news_list = response.json()  # API JSON formatında veri döndürüyor

        for news in news_list:
            title = news.get("title")
            date = parse_datetime(news.get("date"))  # String'i DateTime objesine çeviriyoruz
            content = news.get("content", "")
            tickers = news.get("tickers", "")
            image = news.get("image", "")
            link = news.get("link", "")
            author = news.get("author", "")
            site = news.get("site", "")

            # Eğer aynı başlık ve tarihli haber zaten varsa, ekleme
            if not SpecialNews.objects.filter(title=title, date=date).exists():
                SpecialNews.objects.create(
                    title=title,
                    date=date,
                    content=content,
                    tickers=tickers,
                    image=image,
                    link=link,
                    author=author,
                    site=site
                )

        print("SpecialNews başarıyla güncellendi.")
    else:
        print(f"Hata: API isteği başarısız oldu. Status Code: {response.status_code}")

def fetch_and_store_general_news():
    for news_type, url in API_ENDPOINTS.items():
        response = requests.get(url)

        if response.status_code == 200:
            news_list = response.json()  # JSON veriyi al

            for news in news_list:
                title = news.get("title")
                published_date = parse_datetime(news.get("publishedDate"))  # String → DateTime
                publisher = news.get("publisher", "")
                image = news.get("image", "")
                site = news.get("site", "")
                text = news.get("text", "")  # İçeriği `text` alanına kaydet
                url = news.get("url", "")
                symbol = news.get("symbol", None)  # Opsiyonel sembol bilgisi olabilir

                # Aynı başlık ve tarihli haber varsa, ekleme
                if not GeneralNews.objects.filter(title=title, published_date=published_date).exists():
                    GeneralNews.objects.create(
                        title=title,
                        published_date=published_date,
                        publisher=publisher,
                        image=image,
                        site=site,
                        text=text,  # `content` yerine `text`
                        url=url,
                        symbol=symbol,
                        type=news_type
                    )

            print(f"{news_type.capitalize()} haberleri başarıyla güncellendi.")
        else:
            print(f"Hata: {news_type} API isteği başarısız oldu. Status Code: {response.status_code}")

def get_related_general_news(special_news):
    """
    SpecialNews modelindeki tickers alanını ':' ile ayırıp,
    GeneralNews modelinde symbol ile eşleşen haberleri döndürür.
    """
    if not special_news.tickers:
        return GeneralNews.objects.none()  # Eğer tickers boşsa, boş queryset döndür

    tickers_list = [ticker.split(":")[1] for ticker in special_news.tickers.split() if ":" in ticker]

    return GeneralNews.objects.filter(symbol__in=tickers_list).order_by('-published_date')

def get_related_to_symbol(symbol):
    """
    GeneralNews modelinde symbol ile eşleşen haberleri döndürür.
    """
    return GeneralNews.objects.filter(symbol__in=symbol).order_by('-published_date')

@email_verification_required
def special_news_list(request):
    news = SpecialNews.objects.all().order_by('-date')  # En yeni haberleri getir
    return render(request, 'news/special_news.html', {'news': news})  # Verileri şablona gönder


@email_verification_required
def special_news_detail(request, id):
    news_item = get_object_or_404(SpecialNews, id=id)
    related_items = get_related_general_news(news_item)  # İlgili haberleri getir

    return render(request, 'news/special_news_detail.html', {
        'news_item': news_item,
        'related_items': related_items
    })

