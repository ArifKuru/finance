from django.db import models

from currencies.models import Currency


# Create your models here.

class Country(models.Model):
    name = models.CharField(max_length=100)
    iso_code = models.CharField(max_length=3)
    iso_code_3 = models.CharField(max_length=4)
    currency_code = models.CharField(max_length=10, null=True, blank=True)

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



from django.db import models

class EconomicEvent(models.Model):
    date = models.DateTimeField()
    country = models.ForeignKey('Country', on_delete=models.CASCADE, related_name='economic_events')
    event = models.CharField(max_length=255)
    currency = models.CharField(max_length=10)

    previous = models.DecimalField(max_digits=20, decimal_places=4, null=True, blank=True)
    estimate = models.DecimalField(max_digits=20, decimal_places=4, null=True, blank=True)
    actual = models.DecimalField(max_digits=20, decimal_places=4, null=True, blank=True)
    change = models.DecimalField(max_digits=20, decimal_places=4, null=True, blank=True)
    change_percentage = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    unit = models.CharField(max_length=20, null=True, blank=True)
    impact = models.CharField(max_length=20, choices=[
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High')
    ])

    def __str__(self):
        return f"{self.date.strftime('%Y-%m-%d')} - {self.event} ({self.country.iso_code})"