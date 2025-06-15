from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
import requests
from django.utils.dateparse import parse_datetime

from news.views import get_related_general_news, get_related_to_symbol, fetch_and_store_special_news, \
    fetch_and_store_general_news
# Create your views here.
from .models import Currency, CurrencyData
from itertools import chain

def currencies_api(request):
    currency_pairs = [
        "EURUSD", "USDJPY", "GBPUSD", "USDCHF", "AUDUSD", "USDCAD", "NZDUSD", "EURGBP",
        "EURJPY", "GBPJPY", "CHFJPY", "EURCHF", "EURCAD", "GBPCAD", "AUDJPY", "AUDNZD",
        "AUDCAD", "NZDJPY", "CADJPY", "EURAUD", "GBPAUD", "NZDCAD", "EURNZD", "GBPNZD",
        "USDSEK", "USDNOK", "USDDKK", "USDSGD", "USDHKD", "USDCNH", "USDMXN", "USDZAR",
        "USDBRL", "USDINR", "USDKRW", "USDTHB", "USDIDR", "USDTWD", "USDMYR", "USDPHP",
        "USDRUB", "USDPLN", "USDHUF", "USDCZK", "USDILS", "USDSAR", "USDAED", "USDTRY",
        "EURSEK", "EURNOK", "EURDKK", "EURPLN", "EURHUF", "EURCZK", "EURILS", "EURRUB",
        "EURSGD", "EURHKD", "EURTRY",
        "GBPSEK", "GBPNOK", "GBPDKK", "GBPPLN", "GBPHUF", "GBPCZK", "GBPSGD", "GBPHKD",
        "AUDSGD", "AUDHKD", "AUDCHF", "AUDPLN", "AUDHUF", "AUDCZK", "NZDSGD", "NZDHKD",
        "NZDCHF", "CADCHF", "CADSGD", "CADHKD", "CHFSGD", "CHFHKD", "SGDHKD", "ZARJPY",
        "NOKSEK", "SEKDKK", "NOKDKK", "PLNHUF", "CZKPLN", "HUFCZK", "DKKSEK", "DKKNOK",
        "SGDMYR", "SGDIDR", "SGDTHB", "SGDPHP", "SGDTWD", "SGDKRW", "SGDCNY", "HKDCNY",
        "CNYJPY", "CNYINR", "BRLJPY", "INRJPY"
    ]
    currencies = Currency.objects.filter(symbol__in=currency_pairs)
    data = [
        {
            "id": currency.id,
            "symbol": currency.symbol,
            "fromCurrency": currency.fromCurrency,
            "toCurrency": currency.toCurrency,
            "fromCountryCode": currency.fromCountryCode,
            "toCountryCode": currency.toCountryCode,
        }
        for currency in currencies
    ]
    return JsonResponse({"currencies": data})
def currency_list(request):
    currency_pairs = [
        "EURUSD", "USDJPY", "GBPUSD", "USDCHF", "AUDUSD", "USDCAD", "NZDUSD", "EURGBP",
        "EURJPY", "GBPJPY", "CHFJPY", "EURCHF", "EURCAD", "GBPCAD", "AUDJPY", "AUDNZD",
        "AUDCAD", "NZDJPY", "CADJPY", "EURAUD", "GBPAUD", "NZDCAD", "EURNZD", "GBPNZD",
        "USDSEK", "USDNOK", "USDDKK", "USDSGD", "USDHKD", "USDCNH", "USDMXN", "USDZAR",
        "USDBRL", "USDINR", "USDKRW", "USDTHB", "USDIDR", "USDTWD", "USDMYR", "USDPHP",
        "USDRUB", "USDPLN", "USDHUF", "USDCZK", "USDILS", "USDSAR", "USDAED", "USDTRY",
        "EURSEK", "EURNOK", "EURDKK", "EURPLN", "EURHUF", "EURCZK", "EURILS", "EURRUB",
        "EURSGD", "EURHKD", "EURTRY",
        "GBPSEK", "GBPNOK", "GBPDKK", "GBPPLN", "GBPHUF", "GBPCZK", "GBPSGD", "GBPHKD",
        "AUDSGD", "AUDHKD", "AUDCHF", "AUDPLN", "AUDHUF", "AUDCZK", "NZDSGD", "NZDHKD",
        "NZDCHF", "CADCHF", "CADSGD", "CADHKD", "CHFSGD", "CHFHKD", "SGDHKD", "ZARJPY",
        "NOKSEK", "SEKDKK", "NOKDKK", "PLNHUF", "CZKPLN", "HUFCZK", "DKKSEK", "DKKNOK",
        "SGDMYR", "SGDIDR", "SGDTHB", "SGDPHP", "SGDTWD", "SGDKRW", "SGDCNY", "HKDCNY",
        "CNYJPY", "CNYINR", "BRLJPY", "INRJPY"
    ]
    # Sadece sembol alanını almak için values_list kullanıyoruz.
    currencies = Currency.objects.filter(symbol__in=currency_pairs)
    return render(request, 'currencies/currencies_list.html', {'currencies': currencies})


# Belirli bir döviz biriminin detay verilerini göster
def currency_detail(request, currency_id):
    # 1) Veritabanından döviz bilgilerini al
    currency = get_object_or_404(Currency, pk=currency_id)
    data = currency.data.all().order_by('-timestamp')  # Örnek: En son veriyi çekmek
    related_items = chain(
        get_related_to_symbol(currency.fromCurrency),
        get_related_to_symbol(currency.toCurrency)
    )
    # 3) Şablona verileri gönder
    context = {
        'currency': currency,
        'data': data,
        'related_items': related_items,
    }
    return render(request, 'currencies/currency_detail.html',context)



API_KEY = "cw7MEZ8NYCL8fZeBrcmkmRsS9CmYhmcR"
BASE_URL = "https://financialmodelingprep.com/stable/historical-chart/5min"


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
        "currency": currency.symbol,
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

country_currency_mapping = {
    "USD": "US", "VI": "VI", "AFN": "AF", "AX": "AX", "EUR": "EU", "DE": "DE", "ARS": "AR", "AL": "AL",
    "AWG": "AW", "BZD": "BZ", "AOA": "AO", "BMD": "BM", "BHD": "BH", "BDT": "BD", "BBD": "BB", "BYR": "BY",
    "BAM": "BA", "BWP": "BW", "BRL": "BR", "BND": "BN", "BGN": "BG", "CDF": "CD", "XCD": "XCD", "BSD": "BS",
    "BNT": "BN", "BGD": "BD", "GBP": "GB", "CAD": "CA", "AUD": "AU", "JMD": "JM", "MXN": "MX", "INR": "IN",
    "JPY": "JP", "IDR": "ID", "LKR": "LK", "SGD": "SG", "ZAR": "ZA", "PLN": "PL", "VND": "VN", "TRY": "TR",
    "TND": "TN", "TZS": "TZ", "THB": "TH", "VUV": "VU", "UZS": "UZ", "SEK": "SE", "NOK": "NO", "DKK": "DK",
    "HKD": "HK", "CNH": "CN", "RUB": "RU", "HUF": "HU", "CZK": "CZ", "ILS": "IL", "SAR": "SA", "AED": "AE",
    "MYR": "MY", "PHP": "PH", "KRW": "KR", "TWD": "TW", "CNY": "CN", "NZD": "NZ","CHF": "CH"
}

def update_currency_country_codes():
     """
     Currency modelindeki fromCountryCode ve toCountryCode alanlarını
     country_currency_mapping sözlüğüne göre günceller.
     """
     currencies = Currency.objects.all()
     updated_count = 0

     for currency in currencies:
         from_country_code = country_currency_mapping.get(currency.fromCurrency)
         to_country_code = country_currency_mapping.get(currency.toCurrency)

         if from_country_code:
             currency.fromCountryCode = from_country_code
         if to_country_code:
             currency.toCountryCode = to_country_code

         currency.save()
         updated_count += 1

     return JsonResponse({"message": f"{updated_count} records updated."})