from django.db import models

# Özel haberler için model
class SpecialNews(models.Model):
    id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=255)
    date = models.DateTimeField()
    content = models.TextField()
    tickers = models.CharField(max_length=100, blank=True, null=True)  # Hisse senedi sembolleri
    image = models.URLField(blank=True, null=True)
    link = models.URLField()
    author = models.CharField(max_length=255)
    site = models.CharField(max_length=255)

    class Meta:
        unique_together = ('title', 'date')  # Aynı başlık ve tarihli haber tekrar eklenemez

    def __str__(self):
        return self.title


# Genel, Stock, Crypto ve Forex haberleri için model
class GeneralNews(models.Model):
    symbol = models.CharField(max_length=50, blank=True, null=True)  # Null olabilir
    published_date = models.DateTimeField()
    publisher = models.CharField(max_length=255)
    title = models.CharField(max_length=255)
    image = models.URLField(blank=True, null=True)
    site = models.CharField(max_length=255)
    text = models.TextField()
    url = models.URLField()
    type=models.CharField(max_length=50,null=True)
    class Meta:
        unique_together = ('title', 'published_date')  # Aynı başlık ve tarihli haber tekrar eklenemez

    def __str__(self):
        return self.title
