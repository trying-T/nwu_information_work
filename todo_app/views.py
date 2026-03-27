from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Case, Count, F, IntegerField, Q, Value, When
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CategoryForm, LoginForm, RegisterForm, TodoFilterForm, TodoForm
from .models import Category, Todo
from .utils import DEFAULT_CATEGORIES, ensure_default_categories


def login_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect('todo_app:todo_list')

    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        username = form.cleaned_data['username']
        password = form.cleaned_data['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            ensure_default_categories(user)
            messages.success(request, f'欢迎回来，{user.username}。')
            return redirect(request.GET.get('next') or 'todo_app:todo_list')
        messages.error(request, '用户名或密码错误，请重新输入。')

    return render(
        request,
        'todo_app/login.html',
        {
            'form': form,
            'auth_title': '把今天要完成的事，收进同一张任务蓝图。',
            'auth_description': '登录后即可查看统计、筛选任务、管理分类，并随时追踪即将到期与逾期事项。',
        },
    )


def register_view(request: HttpRequest) -> HttpResponse:
    if request.user.is_authenticated:
        return redirect('todo_app:todo_list')

    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        ensure_default_categories(user)
        messages.success(request, '注册成功，请使用你的账号登录系统。')
        return redirect('todo_app:login')

    return render(
        request,
        'todo_app/register.html',
        {
            'form': form,
            'auth_title': '创建你的专属任务控制台。',
            'auth_description': '系统会自动初始化学习、工作、生活、其他四个默认分类，方便你立即开始记录。',
        },
    )


@login_required
def logout_view(request: HttpRequest) -> HttpResponse:
    if request.method == 'POST':
        logout(request)
        messages.success(request, '你已安全退出系统。')
    return redirect('todo_app:login')


def _build_sort_order(sort_value: str):
    if sort_value == 'deadline_asc':
        return [F('deadline').asc(nulls_last=True), '-created_at']
    if sort_value == 'priority_desc':
        return [
            Case(
                When(priority=Todo.Priority.HIGH, then=Value(0)),
                When(priority=Todo.Priority.MEDIUM, then=Value(1)),
                default=Value(2),
                output_field=IntegerField(),
            ),
            F('deadline').asc(nulls_last=True),
            '-created_at',
        ]
    return ['-created_at']


@login_required
def todo_list(request: HttpRequest, preset: str = 'all') -> HttpResponse:
    ensure_default_categories(request.user)

    todos = Todo.objects.filter(user=request.user).select_related('category')
    filter_data = request.GET.copy()
    if 'status' not in filter_data:
        filter_data['status'] = preset if preset in {'completed', 'overdue'} else 'all'
    if 'sort' not in filter_data:
        filter_data['sort'] = 'created_desc'

    filter_form = TodoFilterForm(filter_data or None, user=request.user)
    if filter_form.is_valid():
        keyword = filter_form.cleaned_data['keyword']
        category = filter_form.cleaned_data['category']
        status = filter_form.cleaned_data['status']
        priority = filter_form.cleaned_data['priority']
        sort = filter_form.cleaned_data['sort']
    else:
        keyword = ''
        category = None
        status = preset if preset in {'completed', 'overdue'} else 'all'
        priority = ''
        sort = 'created_desc'

    if keyword:
        todos = todos.filter(title__icontains=keyword)
    if category:
        todos = todos.filter(category=category)
    if priority:
        todos = todos.filter(priority=priority)
    if status == 'completed':
        todos = todos.filter(status=Todo.Status.COMPLETED)
    elif status == 'pending':
        todos = todos.filter(status=Todo.Status.PENDING)
    elif status == 'overdue':
        todos = todos.filter(status=Todo.Status.PENDING, deadline__lt=timezone.now())

    todos = todos.order_by(*_build_sort_order(sort))

    all_todos = Todo.objects.filter(user=request.user)
    now = timezone.now()
    total_count = all_todos.count()
    completed_count = all_todos.filter(status=Todo.Status.COMPLETED).count()
    pending_count = all_todos.filter(status=Todo.Status.PENDING).count()
    overdue_count = all_todos.filter(status=Todo.Status.PENDING, deadline__lt=now).count()
    completion_rate = round((completed_count / total_count) * 100) if total_count else 0

    upcoming_todos = (
        all_todos.filter(
            status=Todo.Status.PENDING,
            deadline__isnull=False,
            deadline__gte=now,
            deadline__lte=now + timedelta(hours=24),
        )
        .select_related('category')
        .order_by('deadline')[:4]
    )

    category_stats = []
    for category_item in request.user.categories.annotate(
        todo_count=Count('todos'),
        completed_count=Count('todos', filter=Q(todos__status=Todo.Status.COMPLETED)),
    ).order_by('name'):
        percentage = round((category_item.todo_count / total_count) * 100) if total_count else 0
        category_stats.append(
            {
                'name': category_item.name,
                'count': category_item.todo_count,
                'completed_count': category_item.completed_count,
                'percentage': percentage,
            }
        )

    page_map = {
        'all': ('任务总览', '今日控制台', '集中查看、筛选并推进你的全部待办事项。'),
        'completed': ('已完成任务', '完成清单', '回顾已经收尾的任务，必要时也可恢复为未完成。'),
        'overdue': ('逾期任务', '风险面板', '优先处理已经超时的事项，避免任务继续堆积。'),
    }
    page_kicker, page_title, page_description = page_map.get(preset, page_map['all'])

    return render(
        request,
        'todo_app/todo_list.html',
        {
            'filter_form': filter_form,
            'todos': todos,
            'total_count': total_count,
            'completed_count': completed_count,
            'pending_count': pending_count,
            'overdue_count': overdue_count,
            'completion_rate': completion_rate,
            'upcoming_todos': upcoming_todos,
            'category_stats': category_stats,
            'page_kicker': page_kicker,
            'page_title': page_title,
            'page_description': page_description,
            'section': preset,
            'default_category_names': ' / '.join(DEFAULT_CATEGORIES),
        },
    )


@login_required
def todo_create(request: HttpRequest) -> HttpResponse:
    ensure_default_categories(request.user)
    form = TodoForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        todo = form.save(commit=False)
        todo.user = request.user
        todo.save()
        messages.success(request, '任务已创建，已加入你的任务列表。')
        return redirect('todo_app:todo_list')

    return render(
        request,
        'todo_app/todo_form.html',
        {
            'form': form,
            'page_title': '新增任务',
            'page_description': '把重要事项记录下来，并为它设置清晰的分类、优先级和截止时间。',
            'submit_label': '保存任务',
            'section': 'all',
        },
    )


@login_required
def todo_edit(request: HttpRequest, pk: int) -> HttpResponse:
    ensure_default_categories(request.user)
    todo = get_object_or_404(Todo, pk=pk, user=request.user)
    form = TodoForm(request.POST or None, instance=todo, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, '任务内容已更新。')
        return redirect('todo_app:todo_list')

    return render(
        request,
        'todo_app/todo_form.html',
        {
            'form': form,
            'page_title': '编辑任务',
            'page_description': '更新任务标题、时间或备注，让当前计划保持准确。',
            'submit_label': '保存修改',
            'todo': todo,
            'section': 'all',
        },
    )


@login_required
def todo_complete(request: HttpRequest, pk: int) -> HttpResponse:
    todo = get_object_or_404(Todo, pk=pk, user=request.user)
    if request.method == 'POST':
        todo.status = Todo.Status.COMPLETED
        todo.finished_at = timezone.now()
        todo.save(update_fields=['status', 'finished_at', 'updated_at'])
        messages.success(request, f'“{todo.title}”已标记为完成。')
    return redirect(request.META.get('HTTP_REFERER', 'todo_app:todo_list'))


@login_required
def todo_restore(request: HttpRequest, pk: int) -> HttpResponse:
    todo = get_object_or_404(Todo, pk=pk, user=request.user)
    if request.method == 'POST':
        todo.status = Todo.Status.PENDING
        todo.finished_at = None
        todo.save(update_fields=['status', 'finished_at', 'updated_at'])
        messages.success(request, f'“{todo.title}”已恢复为未完成。')
    return redirect(request.META.get('HTTP_REFERER', 'todo_app:todo_list'))


@login_required
def todo_delete(request: HttpRequest, pk: int) -> HttpResponse:
    todo = get_object_or_404(Todo, pk=pk, user=request.user)
    if request.method == 'POST':
        title = todo.title
        todo.delete()
        messages.success(request, f'“{title}”已删除。')
    return redirect(request.META.get('HTTP_REFERER', 'todo_app:todo_list'))


@login_required
def category_list(request: HttpRequest, pk: int | None = None) -> HttpResponse:
    ensure_default_categories(request.user)
    category = None
    if pk is not None:
        category = get_object_or_404(Category, pk=pk, user=request.user)

    form = CategoryForm(request.POST or None, user=request.user, instance=category)
    if request.method == 'POST' and form.is_valid():
        category_item = form.save(commit=False)
        category_item.user = request.user
        category_item.save()
        messages.success(request, '分类已保存。' if category else '分类已创建。')
        return redirect('todo_app:category_list')

    categories = request.user.categories.annotate(todo_count=Count('todos')).order_by('name')
    return render(
        request,
        'todo_app/category_list.html',
        {
            'form': form,
            'categories': categories,
            'editing_category': category,
            'section': 'categories',
        },
    )


@login_required
def category_delete(request: HttpRequest, pk: int) -> HttpResponse:
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if request.method == 'POST':
        if category.todos.exists():
            messages.error(request, '该分类下仍有关联任务，请先调整任务分类后再删除。')
        else:
            name = category.name
            category.delete()
            messages.success(request, f'分类“{name}”已删除。')
    return redirect('todo_app:category_list')
