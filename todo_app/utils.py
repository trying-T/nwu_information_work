from django.contrib.auth.models import User

from .models import Category

DEFAULT_CATEGORIES = ['学习', '工作', '生活', '其他']


def ensure_default_categories(user: User) -> None:
    existing = set(Category.objects.filter(user=user).values_list('name', flat=True))
    Category.objects.bulk_create(
        [Category(user=user, name=name) for name in DEFAULT_CATEGORIES if name not in existing]
    )
