from django.shortcuts import render, get_object_or_404, redirect

# Create your views here.
from django.shortcuts import render
from django.http import JsonResponse

from community.models import Tag, Post
from news.models import GeneralNews
from .models import MacroeconomicIndicator, Country, EconomicEvent,Currency
from django.db import models


# Dashboard Sayfası
def map_dashboard(request):
    return render(request, 'countries/map_dashboard.html')

# API Verisi Sağlayan Endpoint
from django.db.models import Max, Subquery, OuterRef, Q


def get_indicator_data(request, indicator_name):
    selected_country = request.GET.get('country', None)

    latest_entries = (
        MacroeconomicIndicator.objects
        .filter(indicator_name=indicator_name)
    )

    if selected_country:
        latest_entries = latest_entries.filter(country__iso_code_3=selected_country)

    latest_entries = latest_entries.filter(
        date__in=Subquery(
            MacroeconomicIndicator.objects
            .filter(
                indicator_name=indicator_name,
                country__iso_code=OuterRef('country__iso_code')
            )
            .values('date')[:1]
        )
    )

    data = [
        {
            "country": entry.country.name,
            "iso_code": entry.country.iso_code_3,
            "value": float(entry.indicator_value)
        }
        for entry in latest_entries
    ]

    return JsonResponse({"indicator": indicator_name, "data": data})



def country_detail(request, iso_code_3):
    country = get_object_or_404(Country, iso_code_3=iso_code_3.upper())
    return render(request, "countries/country_detail.html", {
        "selected_code": iso_code_3.upper(),
        "currency_code": country.currency_code,
        "iso_code_2": country.iso_code
    })



def get_country_list(request):
    countries = Country.objects.all().values("name", "iso_code_3")
    return JsonResponse(list(countries), safe=False)


def economic_events_by_country(request, iso_code_3):
    try:
        country = Country.objects.get(iso_code_3=iso_code_3.upper())
    except Country.DoesNotExist:
        return JsonResponse({"error": "Country not found."}, status=404)

    events = EconomicEvent.objects.filter(country=country).order_by("-date")[:100]  # örnek: son 100 kayıt

    data = [
        {
            "date": event.date.strftime("%Y-%m-%d %H:%M"),
            "event": event.event,
            "currency": event.currency,
            "previous": event.previous,
            "estimate": event.estimate,
            "actual": event.actual,
            "change": event.change,
            "change_percentage": event.change_percentage,
            "unit": event.unit,
            "impact": event.impact,
        }
        for event in events
    ]

    return JsonResponse({"country": country.name, "iso_code_3": iso_code_3, "events": data})


def filter_currencies_by_code(request, code):
    code = code.upper()

    currencies = Currency.objects.filter(
        models.Q(fromCurrency=code) | models.Q(toCurrency=code)
    ).values("id", "symbol", "fromCurrency", "toCurrency", "fromCountryCode", "toCountryCode")

    return JsonResponse({"results": list(currencies)})





def general_news_by_currency(request, iso_code_3):
    try:
        country = Country.objects.get(iso_code_3=iso_code_3.upper())
        currency_code = country.currency_code
    except Country.DoesNotExist:
        return JsonResponse({"error": "Country not found"}, status=404)

    if not currency_code:
        return JsonResponse({"error": "No currency for this country"}, status=400)

    # Bu para biriminin geçtiği tüm symbol kombinasyonlarını oluştur
    currencies = Currency.objects.filter(
        Q(fromCurrency=currency_code) | Q(toCurrency=currency_code)
    )

    symbols = set()
    for c in currencies:
        pair = f"{c.fromCurrency}{c.toCurrency}"
        symbols.add(pair)

    news_qs = GeneralNews.objects.filter(symbol__in=symbols).order_by("-published_date")[:100]

    data = [
        {
            "symbol": n.symbol,
            "title": n.title,
            "published_date": n.published_date.strftime("%Y-%m-%d %H:%M"),
            "publisher": n.publisher,
            "site": n.site,
            "url": n.url,
            "image": n.image,
            "type": n.type,
        }
        for n in news_qs
    ]

    return JsonResponse({"news": data})


def posts_by_currency_country(request, iso_code_3):
    try:
        country = Country.objects.get(iso_code_3=iso_code_3.upper())
    except Country.DoesNotExist:
        return JsonResponse({"error": "Country not found"}, status=404)

    currency_code = country.currency_code
    iso_code_2 = country.iso_code
    iso_code_3 = country.iso_code_3

    # Currency pair'lerden tag candidate'leri oluştur
    tag_names = set([iso_code_2, iso_code_3])  # örnek: "TR", "TUR"

    if currency_code:
        currency_pairs = Currency.objects.filter(
            Q(fromCurrency=currency_code) | Q(toCurrency=currency_code)
        )
        for c in currency_pairs:
            tag_names.add(f"{c.fromCurrency}{c.toCurrency}")

    # Eşleşen tag'leri bul
    tags = Tag.objects.filter(name__in=tag_names)

    # Bu tag'lere sahip post'ları getir
    posts = Post.objects.filter(tags__in=tags).distinct().order_by("-created_at")[:100]

    data = [
        {
            "id": post.id,
            "user": post.user.username,
            "content": post.content,
            "created_at": post.created_at.strftime("%Y-%m-%d %H:%M"),
            "tags": [t.name for t in post.tags.all()]
        }
        for post in posts
    ]

    return JsonResponse({"posts": data})


def redirect_to_country_detail(request, iso_code):
    iso_code = iso_code.upper()

    # Özel durum: EU → Almanya (DEU)
    if iso_code == "EU":
        return redirect('countries:country-detail', iso_code_3='DEU')

    country = get_object_or_404(Country, iso_code=iso_code)
    return redirect('countries:country-detail', iso_code_3=country.iso_code_3)