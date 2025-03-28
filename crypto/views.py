from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
import requests
from django.utils.dateparse import parse_datetime

from news.views import get_related_general_news, get_related_to_symbol
# Create your views here.
from .models import Crypto, CryptoData
from itertools import chain

API_KEY = "cw7MEZ8NYCL8fZeBrcmkmRsS9CmYhmcR"
BASE_URL = "https://financialmodelingprep.com/stable/historical-chart/5min"

# Create your views here.
def fetch_currency_data(request, symbol):
    url = f"{BASE_URL}?symbol={symbol}&apikey={API_KEY}"
    response = requests.get(url)

    if response.status_code != 200:
        return JsonResponse({"error": "API request failed"}, status=500)

    data = response.json()
    if not isinstance(data, list) or len(data) == 0:
        return JsonResponse({"error": "Invalid data format"}, status=400)

    currency, _ = Crypto.objects.get_or_create(symbol=symbol, defaults={"longname": symbol})

    saved_entries = []
    for entry in data:  # Gelen JSON verisini döngüyle işle
        timestamp = parse_datetime(entry["date"])

        # Eğer bu timestamp zaten varsa ekleme
        if CryptoData.objects.filter(crypto=currency, timestamp=timestamp).exists():
            continue

        currency_data = CryptoData.objects.create(
            crypto=currency,
            timestamp=timestamp,
            open=entry["open"],
            high=entry["high"],
            low=entry["low"],
            close=entry["close"],
            volume=entry["volume"]
        )
        saved_entries.append({
            "timestamp": currency_data.timestamp,
            "open": currency_data.open,
            "high": currency_data.high,
            "low": currency_data.low,
            "close": currency_data.close,
            "volume": currency_data.volume
        })

    return JsonResponse({
        "currency": currency.symbol,
        "data_saved": len(saved_entries),
        "entries": saved_entries
    })



def currency_list(request):
    bitcoin_pairs = [
        "BTCUSD",
        "WBTCUSD",
        "BTCBUSD",
        "BTGUSD",
        "BCHUSD",
        "BSVUSD",
        "LBTCUSD",
        "TBTCUSD",
        "SBTCUSD",
        "RENBTCUSD",
        "HBTCUSD",
        "PBTCUSD",
        "OBTCUSD",
        "VBTCUSD",
        "BTCSTUSD",
        "MBTCUSD",
        "UBTCUSD",
        "NBTCUSD",
        "CBTCUSD",
        "FBTCUSD"
    ]
    # Sadece sembol alanını almak için values_list kullanıyoruz.
    currencies = Crypto.objects.filter(symbol__in=bitcoin_pairs)
    return render(request, 'crypto/crypto_list.html', {'currencies': currencies})




def stock_list(request):
    stocks = [
        "AAPL",  # Apple
        "MSFT",  # Microsoft
        "GOOGL",  # Alphabet (Google)
        "AMZN",  # Amazon
        "META",  # Meta Platforms (Facebook)
        "TSLA",  # Tesla
        "NVDA",  # NVIDIA
        "BRK.B",  # Berkshire Hathaway
        "JPM",  # JPMorgan Chase
        "V",  # Visa
        "JNJ",  # Johnson & Johnson
        "WMT",  # Walmart
        "PG",  # Procter & Gamble
        "MA",  # Mastercard
        "UNH",  # UnitedHealth Group
        "DIS",  # Walt Disney
        "HD",  # Home Depot
        "BAC",  # Bank of America
        "PFE",  # Pfizer
        "KO",  # Coca-Cola
        "PEP",  # PepsiCo
        "NFLX",  # Netflix
        "XOM",  # Exxon Mobil
        "INTC",  # Intel
        "CSCO",  # Cisco Systems
        "ADBE",  # Adobe
        "CRM",  # Salesforce
        "T",  # AT&T
        "VZ",  # Verizon
        "NKE",  # Nike
        "ORCL",  # Oracle
        "COST",  # Costco
        "MRK",  # Merck
        "MCD",  # McDonald's
        "BA",  # Boeing
        "ABBV",  # AbbVie
        "QCOM",  # Qualcomm
        "BABA",  # Alibaba
        "TSM",  # Taiwan Semiconductor
        "SAP",  # SAP
        "RIO",  # Rio Tinto
        "BP",  # BP
        "UL",  # Unilever
        "AZN",  # AstraZeneca
        "SNY",  # Sanofi
        "RY",  # Royal Bank of Canada
        "TD",  # Toronto-Dominion Bank
        "HSBC",  # HSBC Holdings
        "LVMUY",  # LVMH
        "SONY"  #  Sony
    ]
    # Sadece sembol alanını almak için values_list kullanıyoruz.
    currencies = Crypto.objects.filter(symbol__in=stocks)
    return render(request, 'stocks/stocks_list.html', {'currencies': currencies})



def index_list(request):
    index_symbols = [
        "^GSPC",  # S&P 500 (ABD)
        "^DJI",  # Dow Jones Industrial Average (ABD)
        "^IXIC",  # NASDAQ Composite (ABD)
        "^RUT",  # Russell 2000 (ABD)
        "^VIX",  # Volatility Index (ABD)
        "^GDAXI",  # DAX 40 (Almanya)
        "^FTSE",  # FTSE 100 (İngiltere)
        "^FCHI",  # CAC 40 (Fransa)
        "^STOXX50E",  # Euro Stoxx 50 (Euro bölgesi)
        "^N225",  # Nikkei 225 (Japonya)
        "^TOPX",  # TOPIX (Japonya)
        "^HSI",  # Hang Seng Index (Hong Kong)
        "^SSEC",  # Shanghai Composite (Çin)
        "^KS11",  # KOSPI (Güney Kore)
        "^TWII",  # TAIEX (Tayvan)
        "^BSESN",  # SENSEX (Hindistan)
        "^NSEI",  # NIFTY 50 (Hindistan)
        "^AXJO",  # ASX 200 (Avustralya)
        "^BVSP",  # Bovespa (Brezilya)
        "XU100.IS"  # BIST 100 (Türkiye - Yahoo Finance’da bu formatta)
    ]
    # Sadece sembol alanını almak için values_list kullanıyoruz.
    currencies = Crypto.objects.filter(symbol__in=index_symbols)
    return render(request, 'indexes/index_list.html', {'currencies': currencies})


def currency_detail(request, currency_id):
    # 1) Veritabanından döviz bilgilerini al
    currency = get_object_or_404(Crypto, pk=currency_id)
    data = currency.data.all().order_by('-timestamp')  # Örnek: En son veriyi çekmek
    related_items = chain(
        get_related_to_symbol(currency.symbol),
    )


    # 3) Şablona verileri gönder
    context = {
        'currency': currency,
        'data': data,
        'related_items': related_items,
    }
    return render(request, 'crypto/asset_detail.html',context)
