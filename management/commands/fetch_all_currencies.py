import requests
import time
import django
import os

# Django projesini tanıt
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'financev1.settings')
django.setup()

from currencies.models import Currency  # Uygulama adını değiştir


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
BASE_URL = "http://127.0.0.1:8000/currencies/fetch/"

def fetch_all_currencies():
    global currency_pairs # Tüm currency çiftlerini al
    for currency in currency_pairs:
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
