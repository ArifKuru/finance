from django.db import models

# Create your models here.
from django.db import models


class Currency(models.Model):
    id = models.AutoField(primary_key=True)
    shortname = models.CharField(max_length=10, unique=True)
    longname = models.CharField(max_length=200)
    first_parity= models.CharField(max_length=10,default="USD")
    second_parity= models.CharField(max_length=10,default="USD")
    def __str__(self):
        return self.shortname


class CurrencyData(models.Model):
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE, related_name='data')
    timestamp = models.DateTimeField()
    open = models.DecimalField(max_digits=10, decimal_places=2)
    high = models.DecimalField(max_digits=10, decimal_places=2)
    low = models.DecimalField(max_digits=10, decimal_places=2)
    close = models.DecimalField(max_digits=10, decimal_places=2)
    def __str__(self):
        return f"{self.currency.shortname} - {self.timestamp}"
