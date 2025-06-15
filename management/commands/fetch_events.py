import os
import django
import requests
from datetime import datetime, timedelta
from django.utils.timezone import make_aware

# Django ayarlarını yükle
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "financev1.settings")
django.setup()

from countries.models import Country, EconomicEvent  # kendi app yoluna göre düzenle

API_KEY = "cw7MEZ8NYCL8fZeBrcmkmRsS9CmYhmcR"
BASE_URL = "https://financialmodelingprep.com/api/v3/economic_calendar"


def to_decimal(value):
    try:
        return float(value) if value is not None else None
    except Exception:
        return None


def save_events(events):
    for item in events:
        iso_code = item.get("country")
        try:
            country = Country.objects.get(iso_code=iso_code)
        except Country.DoesNotExist:
            continue

        try:
            event_date = make_aware(datetime.strptime(item["date"], "%Y-%m-%d %H:%M:%S"))
        except Exception:
            continue

        if EconomicEvent.objects.filter(date=event_date, country=country, event=item["event"]).exists():
            continue

        EconomicEvent.objects.create(
            date=event_date,
            country=country,
            event=item.get("event"),
            currency=item.get("currency") or "",

            previous=to_decimal(item.get("previous")),
            estimate=to_decimal(item.get("estimate")),
            actual=to_decimal(item.get("actual")),
            change=to_decimal(item.get("change")),
            change_percentage=to_decimal(item.get("changePercentage")),
            unit=item.get("unit") or None,
            impact=item.get("impact", "Medium") if item.get("impact") in ["Low", "Medium", "High"] else "Medium"
        )


def fetch_economic_events():
    start_date = datetime(2024, 1, 1)
    end_limit = datetime(2026, 6, 1)

    while start_date < end_limit:
        end_date = start_date + timedelta(days=180)
        print(f"Fetching: {start_date.date()} to {end_date.date()}")

        url = f"{BASE_URL}?from={start_date.date()}&to={end_date.date()}&apikey={API_KEY}"
        try:
            response = requests.get(url)
            response.raise_for_status()
            data = response.json()
            save_events(data)
        except Exception as e:
            print(f"Failed to fetch: {e}")

        start_date = end_date


if __name__ == "__main__":
    fetch_economic_events()
