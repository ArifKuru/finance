from django.contrib import admin

from news.models import SpecialNews, GeneralNews

# Register your models here.
admin.site.register(SpecialNews)
admin.site.register(GeneralNews)

