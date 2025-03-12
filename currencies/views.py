from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
import requests
from django.utils.dateparse import parse_datetime

# Create your views here.
from .models import Currency, CurrencyData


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
        "q": currency.symbol + " Currency",         # Örnek: "EUR/USD" veya "Bitcoin" vb.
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



API_KEY = "cw7MEZ8NYCL8fZeBrcmkmRsS9CmYhmcR"
BASE_URL = "https://financialmodelingprep.com/stable/historical-price-eod/full"


def fetch_currency_data(request, symbol):
    url = f"{BASE_URL}?symbol={symbol}&apikey={API_KEY}"
    response = requests.get(url)

    if response.status_code != 200:
        return JsonResponse({"error": "API request failed"}, status=500)

    data = response.json()
    if not isinstance(data, list) or len(data) == 0:
        return JsonResponse({"error": "Invalid data format"}, status=400)

    currency, _ = Currency.objects.get_or_create(symbol=symbol, defaults={"longname": symbol})

    saved_entries = []
    for entry in data:  # Gelen JSON verisini döngüyle işle
        timestamp = parse_datetime(entry["date"])

        # Eğer bu timestamp zaten varsa ekleme
        if CurrencyData.objects.filter(currency=currency, timestamp=timestamp).exists():
            continue

        currency_data = CurrencyData.objects.create(
            currency=currency,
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
        "currency": currency.shortname,
        "data_saved": len(saved_entries),
        "entries": saved_entries
    })

FOREX_LIST_URL = "https://financialmodelingprep.com/stable/forex-list"

def fetch_and_store_currencies(request):
    url = f"{FOREX_LIST_URL}?apikey={API_KEY}"
    response = requests.get(url)

    if response.status_code != 200:
        return JsonResponse({"error": "API request failed"}, status=500)

    data = response.json()
    if not isinstance(data, list) or len(data) == 0:
        return JsonResponse({"error": "Invalid data format"}, status=400)

    saved_count = 0
    for entry in data:
        symbol = entry.get("symbol")
        from_currency = entry.get("fromCurrency")
        to_currency = entry.get("toCurrency")
        from_name = entry.get("fromName")
        to_name = entry.get("toName")

        # Eğer döviz çifti zaten varsa ekleme, sadece yeni olanları kaydet
        obj, created = Currency.objects.get_or_create(
            symbol=symbol,
            defaults={
                "longname": f"{from_name} to {to_name}",
                "fromCurrency": from_currency,
                "toCurrency": to_currency,
                "fromName": from_name,
                "toName": to_name
            }
        )
        if created:
            saved_count += 1

    return JsonResponse({
        "message": f"{saved_count} new currencies added.",
        "total_currencies": Currency.objects.count()
    })

country_currency_mapping= {
  "USD": "US",
  "VI": "VI",
  "AFN": "AF",
  "AX": "AX",
  "EUR": "EU",
  "DE": "DE",
  "ARS": "AR",
  "AL": "AL",
  "AWG": "AW",
  "BZD": "BZ",
  "AOA": "AO",
  "BMD": "BM",
  "BHD": "BH",
  "BDT": "BD",
  "BBD": "BB",
  "BYR": "BY",
  "BZD": "BZ",
  "BAM": "BA",
  "BWP": "BW",
  "BRL": "BR",
  "BND": "BN",
  "BGN": "BG",
  "CDF": "CD",
  "XCD": "XCD",
  "BND": "BN",
  "BZD": "BZ",
  "BSD": "BS",
  "BMD": "BM",
  "BZD": "BZ",
  "BNT": "BN",
  "BRL": "BR",
  "BGD": "BD",
  "GBP": "GB",
  "CAD": "CA",
  "AUD": "AU",
  "JMD": "JM",
  "MXN": "MX",
  "INR": "IN",
  "JPY": "JP",
  "IDR": "ID",
  "LKR": "LK",
  "SGD": "SG",
  "ZAR": "ZA",
  "PLN": "PL",
  "VND": "VN",
  "TRY": "TR",
  "TND": "TN",
  "TZS": "TZ",
  "THB": "TH",
  "VUV": "VU",
  "UZS": "UZ"
}

# ÜLKELERIN BAYRAKLARI İÇİN ÜLKE KODLARINI CURRENCY KODLARINDAN YAZDIRAN KOD!!!
# def update_currency_country_codes():
#     """
#     Currency modelindeki fromCountryCode ve toCountryCode alanlarını
#     country_currency_mapping sözlüğüne göre günceller.
#     """
#     currencies = Currency.objects.all()
#     updated_count = 0
#
#     for currency in currencies:
#         from_country_code = country_currency_mapping.get(currency.fromCurrency)
#         to_country_code = country_currency_mapping.get(currency.toCurrency)
#
#         if from_country_code:
#             currency.fromCountryCode = from_country_code
#         if to_country_code:
#             currency.toCountryCode = to_country_code
#
#         currency.save()
#         updated_count += 1
#
#     return JsonResponse({"message": f"{updated_count} records updated."})