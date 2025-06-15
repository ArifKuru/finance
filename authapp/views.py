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

import requests
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import Profile, UserType

@login_required
def survey_view(request):
    return render(request, 'auth/survey.html')
@csrf_exempt
@login_required
def submit_survey(request):
    if request.method == "POST":
        try:
            data = request.POST

            # Gerekli alanları al
            J2 = int(data.get("J2"))
            M4 = int(data.get("M4"))
            J4 = int(data.get("J4"))
            J20 = int(data.get("J20"))
            J43 = int(data.get("J43"))
            B14 = int(data.get("B14"))
            A8_2021 = int(data.get("A8_2021"))

            # J20'yi (0–1) aralığında ölçekle (örnek olarak normalize ettik)
            # 1–4 arası değer alıyor → scale = (val - 1) / (4 - 1)
            J20_scaled = (J20 - 1) / 3.0

            # Segmenti tahmin et (0,1,2,3 gibi döner)
            predicted_segment = predict_segment_from_user_input(
                J2, M4, J4, J20_scaled, J43, B14, A8_2021
            )



            user_type_obj, _ = UserType.objects.get_or_create(number=predicted_segment)

            # Kullanıcının profilini güncelle
            profile = request.user.profile
            profile.user_type = user_type_obj
            profile.save()

            return JsonResponse({"success": True})

        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)}, status=500)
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
    send_mail(subject, message, 'noreply@finwise.com', [user.email], fail_silently=False)



import pandas as pd
import joblib
import os
from django.conf import settings

# Dosya yolu settings.BASE_DIR'den oluşturulur
model_path = os.path.join(settings.BASE_DIR, 'authapp', 'models', 'kmeans_model.pkl')
scaler_path = os.path.join(settings.BASE_DIR, 'authapp', 'models', 'surveyscaler.pkl')
# 🎯 Model ve scaler'ı yükle
kmeans = joblib.load(model_path)
scaler = joblib.load(scaler_path)

# 🎯 Segment isimleri
segment_names = {
    0: "📈 Riskli Bilinçli Yatırımcı",
    1: "🧘 Pasif Bilinçli Takipçi",
    2: "🚀 Agresif Cesur Yatırımcı",
    3: "🆘 Finansal Desteğe Muhtaç"
}

# 🎯 Kullanıcıdan gelen verilerle segment tahmini yapan fonksiyon
def predict_segment_from_user_input(
    J2,             # Risk toleransı (1–10)
    M4,             # Finansal bilgi düzeyi (1–7)
    J4,             # Gider karşılama zorluğu (1–3)
    J20_scaled,     # 2000$ çekme güveni (scaled hali)
    J43,            # Emeklilik hedef güveni (1–4)
    B14,            # Yatırımı var mı? (0/1)
    A8_2021         # Hanehalkı gelir düzeyi (1–10)
):
    # 🔧 Feature engineering hesaplamaları
    risk_knowledge_ratio = J2 / (M4 + 1)
    confidence_gap = J43 - J20_scaled
    stress_index = J4 + J20_scaled
    risk_stress_ratio = J2 / (stress_index + 1)

    # 🧩 Tahmin için gereken tüm sütunlar
    data = pd.DataFrame([[
        J2, M4, J43, B14, A8_2021,
        risk_knowledge_ratio, confidence_gap,
        stress_index, risk_stress_ratio
    ]], columns=[
        'J2', 'M4', 'J43', 'B14', 'A8_2021',
        'risk_knowledge_ratio', 'confidence_gap',
        'stress_index', 'risk_stress_ratio'
    ])

    # 🔄 Veriyi ölçekle
    scaled = scaler.transform(data)

    # 🤖 Segment tahmini yap
    segment_id = kmeans.predict(scaled)[0]

    # 🏷️ Segment adını döndür
    return segment_id