from django.contrib import admin

from crypto.models import Crypto,CryptoData

# Register your models here.
admin.site.register(Crypto)
admin.site.register(CryptoData)
