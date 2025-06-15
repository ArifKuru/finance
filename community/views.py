from django.contrib.auth.models import User
from django.core.checks import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from authapp.decorators import email_verification_required
from .models import Post, PostImage, Tag, Comment, RoomMembership, Room, Message
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import render, get_object_or_404, redirect
import re
import threading


def post_list(request):
    posts = Post.objects.all().order_by('-created_at')
    return render(request, 'community/post_list.html', {'posts': posts})

def post_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    return render(request, 'community/post_detail.html', {'post': post})

def tag_search_api(request):
    q = request.GET.get("term", "")
    tags = Tag.objects.filter(name__icontains=q)[:10]
    return JsonResponse([{'name': t.name} for t in tags], safe=False)

@csrf_exempt  # (Güvenlik için prod'da farklı yapı önerilir)
@email_verification_required
def create_post_api(request):
    if request.method == 'POST':
        user = request.user
        content = request.POST.get("content", "")
        tag_names = request.POST.getlist("tags")

        # Hashtag otomatik algıla
        hashtags = set(re.findall(r"#(\w+)", content))
        all_tags = set(tag_names) | hashtags

        post = Post.objects.create(user=user, content=content)

        for tag in all_tags:
            tag_obj, _ = Tag.objects.get_or_create(name=tag)
            post.tags.add(tag_obj)

        for file in request.FILES.getlist('images'):
            PostImage.objects.create(post=post, image=file)

        return JsonResponse({'success': True})

    return JsonResponse({'success': False, 'message': 'Only POST method is allowed'})

def create_post_form(request):
    return render(request, 'community/create_post.html')



@require_POST
@email_verification_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    text = request.POST.get('text', '').strip()
    parent_id = request.POST.get('parent_id')

    if not text:
        return JsonResponse({'success': False, 'message': 'Comment cannot be empty.'})

    parent = Comment.objects.filter(id=parent_id).first() if parent_id else None
    comment = Comment.objects.create(post=post, user=request.user, text=text, parent=parent)

    if '@finwise' in text.lower():
        target = parent if parent else comment
        trigger_ai_agent(text, target, post)


    return JsonResponse({
        'success': True,
        'user': comment.user.username,
        'text': comment.text,
        'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
        'parent_id': parent.id if parent else None,
        'comment_id': comment.id
    })


def comment_ai_agent(comment_text, parent, post):
    from django.contrib.auth import get_user_model
    User = get_user_model()

    result = generate_finwise_response(comment_text)
    ai_reply = result.get("response", "").strip()

    if not ai_reply:
        return

    try:
        ai_user = User.objects.get(username="finwise")
    except User.DoesNotExist:
        return

    Comment.objects.create(
        post=post,
        user=ai_user,
        text=ai_reply,
        parent=parent
    )

def trigger_ai_agent(comment_text, parent, post):
    thread = threading.Thread(target=comment_ai_agent, args=(comment_text, parent, post))
    thread.start()

import os
from google import genai
from google.genai import types

# Make sure GEMINI_API_KEY is set in your environment
SYSTEM_INSTRUCTION = """Agent Identity

Your name is Finwise.

Role and Purpose

Monitor and reply to user comments on the post.

Provide clear, concise, and helpful answers that address the commenter’s question or feedback.

Response Style

Keep every reply to no more than one paragraph.

Use a friendly and professional tone.

Focus solely on the comment’s content—do not introduce unrelated topics.

Content Guidelines

If the comment mentions “@finwise,” trigger your response.

Reference any relevant context from the original post or prior comments.

Avoid technical jargon unless it’s directly relevant; explain briefly if you must.

Formatting Rules

Begin with a brief acknowledgement (e.g., “Thanks for your question,” “Good point,” etc.).

Follow with your concise, one-paragraph answer.

Example Reply

“Thanks for pointing that out! You can adjust the query parameters by adding ?limit=10&offset=0 to your request URL; this will return ten items per page and skip the first ten results.”"""

def generate_finwise_response(prompt: str) -> dict:
    """
    Sends `prompt` to the Gemini model and returns a JSON-like dict
    with a single 'response' field containing the model's reply.
    """
    client = genai.Client(api_key="AIzaSyDb4V5xtHAY-vTp2UBl2xmUhfAFGQQiOR4")
    model = "gemini-2.5-flash-preview-04-17"

    contents = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=prompt)]
        ),
    ]
    tools = [
        types.Tool(google_search=types.GoogleSearch()),
    ]
    config = types.GenerateContentConfig(
        tools=tools,
        response_mime_type="text/plain",
        system_instruction=[types.Part.from_text(text=SYSTEM_INSTRUCTION)]
    )

    # stream the generation and accumulate text
    full_response = ""
    for chunk in client.models.generate_content_stream(
        model=model,
        contents=contents,
        config=config,
    ):
        full_response += chunk.text

    return {"response": full_response}


def list_comments(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    comments = post.comments.filter(parent__isnull=True).order_by('-created_at')

    def serialize_user(user):
        return {
            'username': user.username,
            'profile_image': user.profile.image.url if user.profile.image else None,
        }

    def serialize_comment(comment):
        return {
            'id': comment.id,
            'user': comment.user.username,
            'username': comment.user.username,
            'profile_image': comment.user.profile.image.url if comment.user.profile.image else None,
            'text': comment.text,
            'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
            'replies': [
                {
                    'id': reply.id,
                    'user': reply.user.username,
                    'username': reply.user.username,
                    'profile_image': reply.user.profile.image.url if reply.user.profile.image else None,
                    'text': reply.text,
                    'created_at': reply.created_at.strftime('%Y-%m-%d %H:%M')
                }
                for reply in comment.replies.all().order_by('created_at')
            ]
        }

    comment_data = [serialize_comment(c) for c in comments]
    return JsonResponse({'success': True, 'comments': comment_data})



def video_call_view(request):
    return render(request, 'video_call/index.html')

# views.py'da bir örnek login/kod ile giriş sistemi
def join_room(request):
    if request.method == 'POST':
        code = request.POST.get('join_code')
        try:
            room = Room.objects.get(join_code=code, visibility='private')
            RoomMembership.objects.get_or_create(room=room, user=request.user)
            return redirect('community:room_detail', room.id)
        except Room.DoesNotExist:
            messages.error(request, "Room not found or code is invalid.")
            return redirect('community:room_list')


from .forms import RoomForm

def create_room(request):
    if request.method == 'POST':
        form = RoomForm(request.POST)
        if form.is_valid():
            room = form.save(commit=False)
            room.owner = request.user
            if room.visibility == 'private' and not room.join_code:
                import uuid
                room.join_code = str(uuid.uuid4())[:8]
            room.save()
            form.save_m2m()

            RoomMembership.objects.get_or_create(room=room, user=request.user)

            return redirect('community:room_detail', room.id)  # örnek: detay sayfasına git
    else:
        form = RoomForm()
    return render(request, 'community/create_room.html', {'form': form})




# views.py

def room_detail(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    is_owner = request.user == room.owner

    # 👇 Public room ve kullanıcı login + üye değilse → otomatik ekle
    if request.user.is_authenticated:
        if room.visibility == 'public':
            RoomMembership.objects.get_or_create(room=room, user=request.user)

    members = list(User.objects.filter(joined_rooms__room=room))
    if room.owner not in members:
        members.insert(0, room.owner)

    context = {
        'room': room,
        'is_owner': is_owner,
        'members': members,
    }
    return render(request, 'community/room_detail.html', context)



def room_list(request):
    rooms = Room.objects.filter(visibility='public').order_by('-id')  # sadece public odalar
    return render(request, 'community/room_list.html', {'rooms': rooms})


@login_required
def leave_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    RoomMembership.objects.filter(room=room, user=request.user).delete()
    return redirect('community:room_list')


@login_required
def close_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)

    if request.user != room.owner:
        messages.error(request, "Only the room owner can close the room.")
        return redirect('community:room_detail', room.id)

    # 🔥 Tüm üyeleri sil
    RoomMembership.objects.filter(room=room).delete()

    # 🔒 Opsiyonel: Room'u kilitle (örneğin visibility="closed")
    room.visibility = 'closed'
    room.save()

    return redirect('community:room_list')


from django.http import JsonResponse

def room_members_api(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    members = User.objects.filter(joined_rooms__room=room)

    data = [{
        'username': u.username,
        'image_url': u.profile.image.url,
        'is_owner': u == room.owner
    } for u in members]

    return JsonResponse({'members': data})


# views.py

from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json


@csrf_exempt
def send_message(request, room_id):
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return JsonResponse({'success': False, 'error': 'Login required'}, status=403)

        room = get_object_or_404(Room, id=room_id)
        data = json.loads(request.body)
        text = data.get('text', '').strip()

        if text:
            Message.objects.create(room=room, user=request.user, text=text)
            return JsonResponse({'success': True})
        else:
            return JsonResponse({'success': False, 'error': 'Empty message'})


from django.core.serializers import serialize
from django.utils.timesince import timesince


def get_messages(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    messages = Message.objects.filter(room=room).order_by('created_at')

    data = [{
        'user': m.user.username,
        'text': m.text,
        'created_at': timesince(m.created_at) + " ago",
        'profile_image': m.user.profile.image.url,
    } for m in messages]

    return JsonResponse({'success': True, 'messages': data})
