from django.contrib.auth.models import User
from django.db import models
from django_countries.fields import CountryField

# Create your models here.

class Profile(models.Model):
    user = models.OneToOneField(User, null=True, on_delete=models.CASCADE)
    bio = models.TextField(null=True, default="Write here about you ,for other authors!")
    userId = models.BigAutoField(primary_key=True)
    country = CountryField()
    image = models.ImageField(upload_to="profiles/", default="profiles/default_profile.png",null=True,blank=True)
    isEmailVerified=models.BooleanField(default=False)
    otp_code = models.CharField(max_length=6, blank=True, null=True)
    def __str__(self):
        return str(self.user)