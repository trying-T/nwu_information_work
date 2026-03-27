from django.contrib import admin

from .models import Category, Todo


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'created_at')
    search_fields = ('name', 'user__username')


@admin.register(Todo)
class TodoAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'category', 'priority', 'status', 'deadline', 'created_at')
    list_filter = ('priority', 'status', 'category')
    search_fields = ('title', 'description', 'remark', 'user__username')
