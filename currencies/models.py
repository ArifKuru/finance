from django.db import models

# Create your models here.
from django.db import models


from django.db import models
from django.utils import timezone


class Currency(models.Model):
    id = models.AutoField(primary_key=True)
    symbol = models.CharField(max_length=10, unique=True)
    longname = models.CharField(max_length=200)
    fromCurrency = models.CharField(max_length=10, default="USD")
    toCurrency = models.CharField(max_length=10, default="USD")
    fromName=models.CharField(max_length=100,null=1)
    toName=models.CharField(max_length=100,null=1)
    fromCountryCode = models.CharField(max_length=2, null=True, blank=True)
    toCountryCode = models.CharField(max_length=2, null=True, blank=True)

    def __str__(self):
        return self.symbol

class CurrencyData(models.Model):
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE, related_name='data')
    timestamp = models.DateTimeField()
    open = models.DecimalField(max_digits=10, decimal_places=5)  # Daha hassas değerler için decimal_places=5 yaptım
    high = models.DecimalField(max_digits=10, decimal_places=5)
    low = models.DecimalField(max_digits=10, decimal_places=5)
    close = models.DecimalField(max_digits=10, decimal_places=5)
    volume = models.IntegerField(default=0)  # Volume ekledim çünkü API'de var
    class Meta:
        unique_together = ('currency', 'timestamp')  # Aynı timestamp için tekrar veri eklenmesin

    def __str__(self):
        return f"{self.currency.symbol} - {self.timestamp}"



class ModelData(models.Model):
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE, related_name='model_data')
    model_name = models.CharField(max_length=100)
    response_json = models.JSONField()  # Raw response
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.currency.symbol} - {self.model_name} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"