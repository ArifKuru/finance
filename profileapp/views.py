from django.http import JsonResponse
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

from authapp.decorators import email_verification_required
from profileapp.forms import ProfileForm


@email_verification_required
def profile(request):
    current_user = request.user
    if request.method == 'POST':
        form = ProfileForm(request.POST, request.FILES, instance=current_user.profile)
        if form.is_valid():
            if current_user.profile.image=="":
                current_user.profile.image="profiles/default_profile.png"
                current_user.profile.save()
            form.save()
            # Profil başarıyla güncellendi, başka bir sayfaya yönlendirilebilirsiniz.
    else:
        form = ProfileForm(instance=current_user.profile)

    context = {
        'form': form
    }
    return render(request, "profile/profile.html", context)

def removeProfileImg(request):
    current_user = request.user
    current_user.profile.image = '/media/profiles/default_profile.png'
    current_user.profile.save()
    return JsonResponse("isRemoved",True)