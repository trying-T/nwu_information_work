from django.urls import path

from . import views

app_name = 'todo_app'

urlpatterns = [
    path('', views.todo_list, name='todo_list'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('todos/completed/', views.todo_list, {'preset': 'completed'}, name='completed_list'),
    path('todos/overdue/', views.todo_list, {'preset': 'overdue'}, name='overdue_list'),
    path('todos/create/', views.todo_create, name='todo_create'),
    path('todos/<int:pk>/edit/', views.todo_edit, name='todo_edit'),
    path('todos/<int:pk>/complete/', views.todo_complete, name='todo_complete'),
    path('todos/<int:pk>/restore/', views.todo_restore, name='todo_restore'),
    path('todos/<int:pk>/delete/', views.todo_delete, name='todo_delete'),
    path('categories/', views.category_list, name='category_list'),
    path('categories/<int:pk>/edit/', views.category_list, name='category_edit'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
]
