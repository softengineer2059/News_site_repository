from django.urls import path
from chats import views


app_name = 'chats'

urlpatterns = [
    path('', views.chat_list_view, name='chat_list'),
    path('get-messages/<int:chat_id>/', views.get_messages_api, name='get_messages'),
    path('send-message/', views.send_message_api, name='send_message'),
    path('create-group/', views.create_group_chat, name='create_group'),
    path('group-info/<int:chat_id>/', views.group_info_view, name='group_info'),
    path('delete-group/<int:chat_id>/', views.delete_group, name='delete_group'),
    path('create-chat/<int:user_id>/', views.create_private_chat, name='create_private_chat'),
    path('search/', views.search_view, name='search'),
    path('search-api/', views.search_api, name='search_api'),
    path('search-messages-api/', views.search_messages_api, name='search_messages_api'),
    path('chat/<int:chat_id>/delete/', views.delete_chat_view, name='delete_chat'),
    path('chat/<int:chat_id>/clear/', views.clear_chat_view, name='clear_chat'),
    path('message/<int:message_id>/delete/', views.delete_message_view, name='delete_message'),
    path('test/', views.test, name='test'),
]