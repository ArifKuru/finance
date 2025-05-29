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

]
