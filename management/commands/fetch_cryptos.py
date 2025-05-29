import requests
import time
import django
import os

from news.views import fetch_and_store_general_news, fetch_and_store_special_news

# Django projesini tanıt
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'financev1.settings')
django.setup()

from currencies.models import Currency  # Uygulama adını değiştir

index_symbols = [
    "^GSPC",     # S&P 500 (ABD)
    "^DJI",      # Dow Jones Industrial Average (ABD)
    "^IXIC",     # NASDAQ Composite (ABD)
    "^RUT",      # Russell 2000 (ABD)
    "^VIX",      # Volatility Index (ABD)
    "^GDAXI",    # DAX 40 (Almanya)
    "^FTSE",     # FTSE 100 (İngiltere)
    "^FCHI",     # CAC 40 (Fransa)
    "^STOXX50E", # Euro Stoxx 50 (Euro bölgesi)
    "^N225",     # Nikkei 225 (Japonya)
    "^TOPX",     # TOPIX (Japonya)
    "^HSI",      # Hang Seng Index (Hong Kong)
    "^SSEC",     # Shanghai Composite (Çin)
    "^KS11",     # KOSPI (Güney Kore)
    "^TWII",     # TAIEX (Tayvan)
    "^BSESN",    # SENSEX (Hindistan)
    "^NSEI",     # NIFTY 50 (Hindistan)
    "^AXJO",     # ASX 200 (Avustralya)
    "^BVSP",     # Bovespa (Brezilya)
    "XU100.IS"   # BIST 100 (Türkiye - Yahoo Finance’da bu formatta)
]
BASE_URL = "http://127.0.0.1:8000/crypto/fetch/"

def fetch_all_currencies():
    global index_symbols # Tüm currency çiftlerini al
    for currency in index_symbols:
        symbol = currency
        url = f"{BASE_URL}{symbol}/"
        try:
            response = requests.get(url)
            if response.status_code == 200:
                print(f"[✓] {symbol} fetched successfully.")
            else:
                print(f"[✗] {symbol} failed: {response.status_code}")
        except Exception as e:
            print(f"[!] {symbol} exception: {e}")
        time.sleep(0.5)  # API'yı boğmamak için küçük bir gecikme

if __name__ == "__main__":

    fetch_all_currencies()
