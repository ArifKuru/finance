from django.shortcuts import render

# Create your views here.
from django.shortcuts import render
from django.http import JsonResponse
from .models import MacroeconomicIndicator, Country

# Dashboard Sayfası
def map_dashboard(request):
    return render(request, 'countries/map_dashboard.html')

# API Verisi Sağlayan Endpoint
from django.db.models import Max, Subquery, OuterRef

def get_indicator_data(request, indicator_name):
    # Get the latest date for each country
    latest_dates = (
        MacroeconomicIndicator.objects
        .filter(indicator_name=indicator_name)
        .values('country__iso_code')
        .annotate(latest_date=Max('date'))
    )

    # Filter records matching the latest date for each country
    latest_entries = (
        MacroeconomicIndicator.objects
        .filter(
            indicator_name=indicator_name,
            date__in=Subquery(
                MacroeconomicIndicator.objects
                .filter(
                    indicator_name=indicator_name,
                    country__iso_code=OuterRef('country__iso_code')
                )
                .values('date')[:1]
            )
        )
    )

    data = [
        {
            "country": entry.country.name,
            "iso_code": entry.country.iso_code,
            "value": float(entry.indicator_value)
        }
        for entry in latest_entries
    ]

    return JsonResponse({"indicator": indicator_name, "data": data})