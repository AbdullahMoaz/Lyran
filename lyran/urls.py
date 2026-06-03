from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
   path('', views.index, name='index'),
   path('login/', views.login_view, name='login'),
   path('signup/', views.signup, name='signup'),
   path('profile/', views.profile, name='profile'),
   path('settings/', views.settings, name='settings'),
   path('logout/', views.logout, name='logout'),
   path('generate/', views.generate, name='generate'),
   path('privacy/', views.privacy, name='privacy'),
   path('terms/', views.terms, name='terms'),
   path('content/<int:id>/', views.view_content, name='view_content'),
   path('content/delete/<int:id>/', views.delete_content, name='delete_content'),
]
