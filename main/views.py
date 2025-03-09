from django.shortcuts import render

from authapp.decorators import email_verification_required


@email_verification_required
def home(request):
    return render(request, 'index.html')
