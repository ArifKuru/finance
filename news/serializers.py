from rest_framework import serializers
from .models import SpecialNews

class SpecialNewsSerializer(serializers.ModelSerializer):
    class Meta:
        model = SpecialNews
        fields = ['id', 'title', 'date', 'author', 'site', 'content', 'image']
