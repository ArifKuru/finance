import json
from django.core.mail import send_mail
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.db import transaction

from .forms import LoginForm, RegisterForm
from django.contrib.auth.models import User
import random
from django.urls import reverse

from .models import Profile


def user_login(request):
    if request.method =="POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            username=form.cleaned_data["username"]
            password = form.cleaned_data["password"]
            user=authenticate(request,username=username,
                              password=password)

            if user is not None:
                if user.is_active:
                    if user.profile.isEmailVerified:
                        login(request,user)
                        return redirect(reverse("home"))
                    else:
                        login(request, user)
                        send_verification_code(user)
                        return redirect("verifyEmail")
                else:
                    messages.info(request,"Disabled Account")
            else:
                messages.info(request,"Check Your Username and Password")
    else:
        form = LoginForm()

    if request.user.is_authenticated:
        return redirect(reverse("home"))

    return render(request,"auth/login.html",{"form":form})


def user_register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            user = form.save()
            Profile.objects.create(user=user)
            send_verification_code(user)
            login(request, user)
            return redirect("verifyEmail")

    else:
        form = RegisterForm()

    if request.user.is_authenticated:
        return redirect(reverse("home"))

    return render(request, "auth/register.html", {"form": form})

def verify_Email(request):
    return render(request,"auth/verifyEmail.html")

@csrf_exempt
def checkOTP(request):
    data = json.loads(request.body)
    input_code = data.get('input', '')

    user_profile = request.user.profile

    if str(input_code) == str(user_profile.otp_code):
        with transaction.atomic():
            user_profile.isEmailVerified = True
            user_profile.otp_code = None  # OTP'yi sıfırla
            user_profile.save()
        return JsonResponse({'status': 'success', 'redirect_url': '/auth/login/'})
    else:
        return JsonResponse({'status': 'false'})

def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out")
    return redirect("login")  # Kullanıcıyı giriş sayfasına yönlendir

def generate_verification_code(user):
    otp = str(random.randint(100000, 999999))  # OTP'yi string olarak saklayalım
    user.profile.otp_code = otp  # OTP'yi profile kaydet
    user.profile.save()
    return otp


def send_verification_code(user):
    otp = generate_verification_code(user)  # OTP'yi üret ve kaydet
    subject = 'Email Verification Code for Readability.Lib'
    message = (f'Thanks for registering to Readability.Lib\n'
               f'Your verification code is: {otp}\n\n'
               f'If this email does not belong to you, please ignore it.')
    send_mail(subject, message, 'noreply@readability.lib', [user.email], fail_silently=False)
