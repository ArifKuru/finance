#!/usr/bin/env python
import os
import django
import requests
from bs4 import BeautifulSoup
from django.db import transaction

# — point this to your Django settings —
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "financev1.settings")
django.setup()

from countries.models import Country

COUNTRY_URL = "https://www.iban.com/country-codes"

def fetch_table(url, cols_idx):
    resp = requests.get(url)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    table = soup.find("table")
    rows = []
    for tr in table.find_all("tr")[1:]:
        tds = tr.find_all("td")
        rows.append([tds[i].get_text(strip=True) for i in cols_idx])
    return rows

@transaction.atomic
def seed_countries():
    # scrape only: Country name, ISO-2, ISO-3
    country_rows = fetch_table(COUNTRY_URL, cols_idx=[0,1,2])

    for name, iso2, iso3 in country_rows:
        country_obj, created = Country.objects.update_or_create(
            iso_code=iso2,
            defaults={
                "name":       name,
                "iso_code_3": iso3,
            }
        )
        print(f"{'Created' if created else 'Updated'}: {name} ({iso2}/{iso3})")

if __name__ == "__main__":
    seed_countries()
