from django.contrib import admin

from authapp.models import Profile, UserType

# Register your models here.
admin.site.register(Profile)
admin.site.register(UserType)
