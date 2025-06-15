from django.contrib import admin

from currencies.models import Currency, CurrencyData, ModelData

# Register your models here.
admin.site.register(Currency)
admin.site.register(CurrencyData)
admin.site.register(ModelData)
