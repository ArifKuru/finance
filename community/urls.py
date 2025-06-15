from django.urls import path
from . import views

app_name = "community"

urlpatterns = [
    path('create/', views.create_post_api, name='create_post_api'),
    path('tags/search/', views.tag_search_api, name='tag_search_api'),  # 👈 EKLENDİ
    path('form/', views.create_post_form, name='create_post_form'),  # sadece form gösterimi
    path('', views.post_list, name='post_list'),  # 👈 Liste
    path('post/<int:post_id>/', views.post_detail, name='post_detail'),  # 👈 Detay
    path('api/comments/<int:post_id>/add/', views.add_comment, name='add_comment'),
    path('api/comments/<int:post_id>/', views.list_comments, name='list_comments'),
    path('videocall/', views.video_call_view, name='video_call'),
    path('rooms/create/', views.create_room, name='create_room'),
    path('rooms/<uuid:room_id>/', views.room_detail, name='room_detail'),
    path('rooms/', views.room_list, name='room_list'),
    path('rooms/join/', views.join_room, name='join_room'),
    path('rooms/<uuid:room_id>/leave/', views.leave_room, name='leave_room'),
    path('rooms/<uuid:room_id>/close/', views.close_room, name='close_room'),
    path('rooms/<uuid:room_id>/members/', views.room_members_api, name='room_members_api'),
path('rooms/<uuid:room_id>/messages/send/', views.send_message, name='send_message'),
path('rooms/<uuid:room_id>/messages/', views.get_messages, name='get_messages'),

]
