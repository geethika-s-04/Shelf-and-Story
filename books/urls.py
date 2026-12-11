
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('library/', views.book_list, name='book_list'),
    path('add-book/', views.book_add, name='book_add'),
    path('book/<int:pk>/', views.book_detail, name='book_detail'),
    path('book/<int:pk>/edit/', views.book_edit, name='book_edit'),
    path('book/<int:pk>/delete/', views.book_delete, name='book_delete'),
    path('reading-goal/', views.reading_goal, name='reading_goal'),
    path('reading-activity/', views.reading_activity, name='reading_activity'),
    path('profile/', views.profile, name='profile'),
]
