
#C:\Users\KhatibS\Graphics_Project\Graphics_v2\image_tool_v2\upload_interface\urls.py

from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('home/', views.home, name='home'),
    path('logout/', views.logout_and_purge, name='logout_and_purge'),
    path('upload/', views.upload_image, name='upload_image'),
    path('export/', views.export_view, name='export_image'),
    path('images/', views.image_manager, name='image_manager'),
]
