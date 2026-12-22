from django.urls import path
from accounts import views


app_name = 'accounts'

urlpatterns = [
    path('login/', views.Login.as_view(), name="login"),
    path("logout/", views.Logout.as_view(), name="logout"),
    path('profile/', views.Account.as_view(), name="profile"),
    path('register/', views.register_view, name='register'),
    path('register-api/', views.register_api_view, name='register_api'),
    path('check-availability/', views.check_availability, name='check_availability'),
    path('change_base_info/', views.change_base_info, name='change_base_info'),
    path('change_password/', views.ChangePasswordView.as_view(), name='change_password'),
    path('upload_avatar/', views.upload_avatar_image, name='upload_avatar'),
    path('contacts/', views.contacts_view, name='contacts'),
    path('contacts/add/<int:user_id>/', views.add_contact, name='add_contact'),
    path('contacts/remove/<int:user_id>/', views.remove_contact, name='remove_contact'),
    path('users/search/', views.search_users_api, name='search_users'),
    path('status/create/', views.create_user_status, name='create_user_status'),
]