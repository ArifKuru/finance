from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required

from authapp.decorators import email_verification_required
from community.models import Comment, Post
from profileapp.forms import ProfileForm
from django.contrib.auth.models import User

# Create your views here.
@email_verification_required
def visit_Profile(request,username):
    visited_user=get_object_or_404(User,username=username)
    posts = Post.objects.filter(user=visited_user).order_by('-created_at')
    comments = Comment.objects.filter(user=visited_user).order_by('-created_at')
    if (visited_user==request.user):
        form = ProfileForm(instance=visited_user.profile)
        context = {
            'form': form,
            'posts': posts,
            'comments': comments,
        }
        return render(request, "profile/profile.html", context)
    context={
        'visited': visited_user,
        'posts': posts,
        'comments': comments,
    }
    return render(request,"profile/visit_Profile.html",context)

@email_verification_required
def profile(request):
    current_user = request.user

    posts = Post.objects.filter(user=current_user).order_by('-created_at')
    comments = Comment.objects.filter(user=current_user).order_by('-created_at')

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
        'form': form,
        'posts': posts,
        'comments': comments,
    }
    return render(request, "profile/profile.html", context)

def removeProfileImg(request):
    current_user = request.user
    current_user.profile.image = '/media/profiles/default_profile.png'
    current_user.profile.save()
    return JsonResponse("isRemoved",True)