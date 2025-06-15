import os
import django
import requests

# Django projesini tanıt
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'financev1.settings')
django.setup()

from countries.models import Country  # kendi app yoluna göre değiştir

def fetch_and_update_currency_codes():
    countries = Country.objects.all()
    for country in countries:
        try:
            url = f"https://restcountries.com/v3.1/alpha/{country.iso_code}"
            response = requests.get(url)
            response.raise_for_status()

            data = response.json()
            currencies = data[0].get("currencies", {})

            if currencies:
                currency_code = list(currencies.keys())[0]
                country.currency_code = currency_code
                country.save()
                print(f"{country.name}: {currency_code}")
            else:
                print(f"{country.name}: No currency found.")
        except Exception as e:
            print(f"Error for {country.name}: {e}")

if __name__ == "__main__":
    fetch_and_update_currency_codes()
