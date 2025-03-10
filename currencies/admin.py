from django.contrib import admin

from currencies.models import Currency,CurrencyData

# Register your models here.
admin.site.register(Currency)
admin.site.register(CurrencyData)
