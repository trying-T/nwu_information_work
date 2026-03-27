from django.conf import settings
from django.db import models
from django.utils import timezone


class Category(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='categories',
        verbose_name='所属用户',
    )
    name = models.CharField('分类名称', max_length=40)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)

    class Meta:
        verbose_name = '分类'
        verbose_name_plural = '分类'
        ordering = ['name']
        constraints = [
            models.UniqueConstraint(fields=['user', 'name'], name='unique_category_per_user'),
        ]

    def __str__(self):
        return self.name


class Todo(models.Model):
    class Priority(models.TextChoices):
        HIGH = 'high', '高'
        MEDIUM = 'medium', '中'
        LOW = 'low', '低'

    class Status(models.TextChoices):
        PENDING = 'pending', '未完成'
        COMPLETED = 'completed', '已完成'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='todos',
        verbose_name='所属用户',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='todos',
        verbose_name='所属分类',
    )
    title = models.CharField('任务标题', max_length=120)
    description = models.TextField('任务描述', blank=True)
    priority = models.CharField(
        '优先级',
        max_length=10,
        choices=Priority.choices,
        default=Priority.MEDIUM,
    )
    status = models.CharField(
        '状态',
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
    )
    deadline = models.DateTimeField('截止时间', blank=True, null=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    finished_at = models.DateTimeField('完成时间', blank=True, null=True)
    remark = models.TextField('备注', blank=True)

    class Meta:
        verbose_name = '待办事项'
        verbose_name_plural = '待办事项'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def is_overdue(self):
        return bool(
            self.status == self.Status.PENDING
            and self.deadline
            and self.deadline < timezone.now()
        )

    @property
    def status_key(self):
        if self.is_overdue:
            return 'overdue'
        return self.status

    @property
    def status_label(self):
        mapping = {
            self.Status.PENDING: '未完成',
            self.Status.COMPLETED: '已完成',
            'overdue': '已逾期',
        }
        return mapping[self.status_key]

    @property
    def status_badge_class(self):
        mapping = {
            self.Status.PENDING: 'badge-soft-primary',
            self.Status.COMPLETED: 'badge-soft-success',
            'overdue': 'badge-soft-danger',
        }
        return mapping[self.status_key]

    @property
    def priority_badge_class(self):
        mapping = {
            self.Priority.HIGH: 'badge-soft-danger',
            self.Priority.MEDIUM: 'badge-soft-warning',
            self.Priority.LOW: 'badge-soft-success',
        }
        return mapping[self.priority]

    @property
    def priority_label(self):
        return dict(self.Priority.choices)[self.priority]
