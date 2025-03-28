from django.urls import path

from .views import profile,removeProfileImg,visit_Profile
from django.contrib.auth import views as auth_views

app_name = 'profile'

urlpatterns = [
    path('', profile, name='profile'),
    path('remove_profile_img/', removeProfileImg, name='remove_profile_img'),
    path("change_password/", auth_views.PasswordChangeView.as_view(template_name="accounts/change_password.html"),
         name="change_password"),
    path("password_change_done/",
         auth_views.PasswordChangeDoneView.as_view(template_name="accounts/password_change_done.html"),
         name="password_change_done"),
    path('<str:username>/', visit_Profile, name='visit_profile'),

]
