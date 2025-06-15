# forms.py
from django import forms
from .models import Room

class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['name', 'description', 'visibility', 'tags']
        widgets = {
            'tags': forms.CheckboxSelectMultiple()
        }
