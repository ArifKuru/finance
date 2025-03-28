from django.db import models

# Create your models here.
from django.db import models

class Crypto(models.Model):
    symbol = models.CharField(max_length=10, unique=True)

    def __str__(self):
        return self.symbol


class CryptoData(models.Model):
    crypto = models.ForeignKey(Crypto, on_delete=models.CASCADE, related_name='data')
    timestamp = models.DateTimeField()
    open = models.DecimalField(max_digits=10, decimal_places=5)  # Daha hassas değerler için decimal_places=5 yaptım
    high = models.DecimalField(max_digits=10, decimal_places=5)
    low = models.DecimalField(max_digits=10, decimal_places=5)
    close = models.DecimalField(max_digits=10, decimal_places=5)
    volume = models.IntegerField(default=0,null=True)  # Volume ekledim çünkü API'de var
    class Meta:
        unique_together = ('crypto', 'timestamp')  # Aynı timestamp için tekrar veri eklenmesin

    def __str__(self):
        return f"{self.crypto.symbol} - {self.timestamp}"
