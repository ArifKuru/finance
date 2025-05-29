from django.urls import path
from .views import gemini_debate_view

urlpatterns = [
    path('debate/', gemini_debate_view, name='gemini-debate'),
]
