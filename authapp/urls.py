from django.contrib import admin
from django.urls import path,include
from authapp import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("verifyEmail/",views.verify_Email,name="verifyEmail"),
    path("login/",views.user_login,name="login"),
    path("register/", views.user_register, name="register"),
    path("logout/",views.logout_view,name="logout"),
    path("reset_password/",auth_views.PasswordResetView.as_view(template_name="auth/password_reset/reset_password.html"),name="reset_password"),
    path("reset_password_sent/", auth_views.PasswordResetDoneView.as_view(template_name="auth/password_reset/reset_password_done.html"), name="password_reset_done"),
    path("reset/<uidb64>/<token>", auth_views.PasswordResetConfirmView.as_view(template_name="auth/password_reset/password_reset_confirm.html"), name="password_reset_confirm"),
    path("reset_password_complete/", auth_views.PasswordResetCompleteView.as_view(template_name="auth/password_reset/password_reset_complete.html"), name="password_reset_complete"),
    path("check-otp/",views.checkOTP,name="check-otp"),
    path('survey/', views.survey_view, name='survey_form'),
    path('survey/submit/', views.submit_survey, name='submit_survey'),
]