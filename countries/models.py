from django.db import models

from currencies.models import Currency


# Create your models here.

class Country(models.Model):
    name = models.CharField(max_length=100)
    iso_code = models.CharField(max_length=3)
    flag_url = models.CharField(max_length=50)
    currency = models.ForeignKey(Currency, on_delete=models.CASCADE, related_name='countries')

    def __str__(self):
        return self.name


class MacroeconomicIndicator(models.Model):
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='macroeconomic_indicators')
    indicator_name = models.CharField(max_length=100)
    indicator_value = models.DecimalField(max_digits=20, decimal_places=2)
    date = models.DateTimeField()

    class Meta:
        unique_together = ('country', 'indicator_name', 'date')  # üçlü benzersizlik

    def __str__(self):
        return f"{self.indicator_name} - {self.country.name}"
