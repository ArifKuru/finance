#!/usr/bin/env python

import os
import re
import time
from datetime import datetime
from decimal import Decimal, InvalidOperation

import django
import requests
import pandas as pd

# Django ortamını başlat
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'financev1.settings')  # Proje adınızı buraya yazın
django.setup()

import pycountry
from countries.models import Country, Currency, MacroeconomicIndicator


def fetch_countries():
    countries = [
        "TR", "US", "DE", "FR", "JP", "CN", "IN", "BR", "CA", "GB",
        "RU", "MX", "KR", "ZA", "IT", "AU", "ES", "ID", "SA", "AR"
    ]

    indicators = {
        "NY.GDP.MKTP.CD": "GDP",
        "NY.GDP.PCAP.CD": "GDP_per_capita",
        "FP.CPI.TOTL.ZG": "Inflation",
        "NE.EXP.GNFS.ZS": "Export_%GDP",
        "NE.IMP.GNFS.ZS": "Import_%GDP",
        "GC.TAX.TOTL.GD.ZS": "Tax_Revenue_%GDP",
        "GC.XPN.TOTL.GD.ZS": "Govt_Expenditure_%GDP",
        "GC.DOD.TOTL.GD.ZS": "Debt_%GDP",
        "SL.UEM.TOTL.ZS": "Unemployment",
        "SL.TLF.CACT.ZS": "Labor_Participation",
        "SE.XPD.TOTL.GD.ZS": "Education_%GDP",
        "SH.XPD.CHEX.GD.ZS": "Health_%GDP",
        "MS.MIL.XPND.GD.ZS": "Military_%GDP",
        "FS.AST.PRVT.GD.ZS": "Financial_Assets_%GDP"
    }

    for indicator_code, indicator_name in indicators.items():
        for iso_code in countries:
            url = f"https://api.worldbank.org/v2/country/{iso_code}/indicator/{indicator_code}?format=json&per_page=10"
            try:
                response = requests.get(url, timeout=10)
            except Exception as e:
                print(f"🌐 İstek hatası: {iso_code} - {indicator_name} -> {e}")
                continue

            if response.status_code != 200:
                print(f"❌ API Hatası: {iso_code} - {indicator_name}")
                continue

            try:
                json_data = response.json()
            except Exception as e:
                print(f"❌ JSON Hatası: {iso_code} - {indicator_name} -> {e}")
                continue

            if len(json_data) < 2 or not isinstance(json_data[1], list):
                continue

            for entry in json_data[1]:
                value = entry.get("value")
                year = entry.get("date")
                country_name = entry.get("country", {}).get("value", "Unknown")

                if value is None or year is None:
                    continue

                try:
                    # Değeri string'e çevir, boşlukları temizle
                    value_str = str(value).strip()  # Örnek: "1.118253e+12"

                    # Bilimsel gösterim için "e" harfini büyük yapalım
                    value_str = value_str.upper()  # Sonuç: "1.118253E+12"

                    # Sadece sayısal karakterler, E, nokta, artı ve eksi işaretlerini bırakıyoruz
                    clean_value_str = re.sub(r"[^\dE\.\+\-]", "", value_str)

                    try:
                        indicator_val = Decimal(clean_value_str)
                    except (InvalidOperation, ValueError):
                        # Eğer doğrudan dönüşüm hata verirse, float'a çevirip tekrar deneyelim.
                        try:
                            indicator_val = Decimal(str(float(clean_value_str)))
                        except Exception:
                            print(
                                f"🚫 Değer dönüştürülemedi ve atlandı: {country_name} - {indicator_name} - {year} -> {value}")
                            continue

                    # Country modelinden ilgili ülkeyi buluyoruz.
                    country_obj = Country.objects.filter(iso_code=iso_code).first()
                    if not country_obj:
                        print(f"❌ Country bulunamadı: {iso_code}")
                        continue

                    # Aynı yıl için daha önce kayıt var mı kontrol edelim.
                    existing = MacroeconomicIndicator.objects.filter(
                        country=country_obj,
                        indicator_name=indicator_name,
                        date__year=int(year)
                    ).exists()

                    if existing:
                        print(f"ℹ️ Zaten kayıtlı: {country_name} - {indicator_name} - {year}")
                        continue

                    # Yeni kayıt ekleyelim.
                    MacroeconomicIndicator.objects.create(
                        country=country_obj,
                        indicator_name=indicator_name,
                        indicator_value=indicator_val,
                        date=datetime(int(year), 1, 1)
                    )
                    print(f"✅ Eklendi: {country_name} - {indicator_name} - {year}")

                except Exception as e:
                    print(f"⚠️ Kayıt hatası: {country_name} - {indicator_name} - {year} => {e}")

            # API'yı çok zorlamamak için isteğe bağlı kısa bir bekleme ekleyebilirsiniz:
            # time.sleep(0.2)


if __name__ == "__main__":

    fetch_countries()
