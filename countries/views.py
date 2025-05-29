from django.shortcuts import render

# Create your views here.
from django.shortcuts import render
from django.http import JsonResponse
from .models import MacroeconomicIndicator, Country

# Dashboard Sayfası
def map_dashboard(request):
    return render(request, 'countries/map_dashboard.html')

# API Verisi Sağlayan Endpoint
def get_indicator_data(request, indicator_name):
    # En son tarihlerden verileri çek
    latest_entries = (
        MacroeconomicIndicator.objects
        .filter(indicator_name=indicator_name)
        .order_by('country__iso_code', '-date')
        .distinct('country__iso_code')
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
