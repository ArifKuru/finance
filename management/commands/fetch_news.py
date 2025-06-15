import django
import os

# Django ortamını ayarlama
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "financev1.settings")  # ← Proje adını güncelle
django.setup()

# Gerekli importlar
from news.views import fetch_and_store_special_news, \
    fetch_and_store_general_news


def run_news_update():
    print("Özel haberler güncelleniyor...")
    fetch_and_store_special_news()

    print("Genel haberler güncelleniyor...")
    fetch_and_store_general_news()

    print("Tüm haber güncelleme işlemleri tamamlandı.")


if __name__ == "__main__":
    run_news_update()
