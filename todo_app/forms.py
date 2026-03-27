from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User

from .models import Category, Todo


def _apply_widget_classes(field, class_name):
    existing = field.widget.attrs.get('class', '')
    field.widget.attrs['class'] = f'{existing} {class_name}'.strip()


class StyledFieldsMixin:
    input_class = 'form-control shell-input'
    select_class = 'form-select shell-input'
    textarea_class = 'form-control shell-input shell-textarea'

    def style_fields(self):
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.Select):
                _apply_widget_classes(field, self.select_class)
            elif isinstance(widget, forms.Textarea):
                _apply_widget_classes(field, self.textarea_class)
            else:
                _apply_widget_classes(field, self.input_class)


class RegisterForm(StyledFieldsMixin, forms.ModelForm):
    password1 = forms.CharField(
        label='密码',
        min_length=6,
        widget=forms.PasswordInput(attrs={'placeholder': '不少于 6 位'}),
    )
    password2 = forms.CharField(
        label='确认密码',
        widget=forms.PasswordInput(attrs={'placeholder': '再次输入密码'}),
    )

    class Meta:
        model = User
        fields = ['username']
        labels = {'username': '用户名'}
        widgets = {
            'username': forms.TextInput(attrs={'placeholder': '请输入用户名'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('该用户名已存在，请更换一个。')
        return username

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('password1') != cleaned_data.get('password2'):
            self.add_error('password2', '两次密码输入不一致。')
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['username'].strip()
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user


class LoginForm(StyledFieldsMixin, AuthenticationForm):
    username = forms.CharField(
        label='用户名',
        widget=forms.TextInput(attrs={'placeholder': '请输入用户名'}),
    )
    password = forms.CharField(
        label='密码',
        widget=forms.PasswordInput(attrs={'placeholder': '请输入密码'}),
    )

    error_messages = {
        'invalid_login': '用户名或密码错误，请重新输入。',
        'inactive': '当前账号不可用，请联系管理员。',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style_fields()


class TodoForm(StyledFieldsMixin, forms.ModelForm):
    deadline = forms.DateTimeField(
        label='截止时间',
        required=False,
        input_formats=['%Y-%m-%dT%H:%M'],
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={'type': 'datetime-local'},
        ),
    )

    class Meta:
        model = Todo
        fields = ['title', 'description', 'category', 'priority', 'deadline', 'remark']
        labels = {
            'title': '任务标题',
            'description': '任务描述',
            'category': '所属分类',
            'priority': '优先级',
            'remark': '备注',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': '例如：完成数据库课程设计报告'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': '补充任务背景、执行步骤或注意事项'}),
            'remark': forms.Textarea(attrs={'rows': 3, 'placeholder': '填写补充备注，可选'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(user=user).order_by('name')
        self.fields['category'].empty_label = '请选择分类'
        self.style_fields()

    def clean_title(self):
        title = self.cleaned_data['title'].strip()
        if not title:
            raise forms.ValidationError('任务标题不能为空。')
        return title


class CategoryForm(StyledFieldsMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        labels = {'name': '分类名称'}
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': '例如：考研 / 实验 / 家庭事务'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.style_fields()

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        queryset = Category.objects.filter(user=self.user, name=name)
        if self.instance.pk:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise forms.ValidationError('同一用户下分类名称不能重复。')
        return name


class TodoFilterForm(StyledFieldsMixin, forms.Form):
    STATUS_CHOICES = [
        ('all', '全部任务'),
        ('pending', '未完成'),
        ('completed', '已完成'),
        ('overdue', '已逾期'),
    ]
    SORT_CHOICES = [
        ('created_desc', '按创建时间'),
        ('deadline_asc', '按截止时间'),
        ('priority_desc', '按优先级'),
    ]

    keyword = forms.CharField(
        label='关键字',
        required=False,
        widget=forms.TextInput(attrs={'placeholder': '搜索任务标题'}),
    )
    category = forms.ModelChoiceField(
        label='分类',
        queryset=Category.objects.none(),
        required=False,
        empty_label='全部分类',
    )
    status = forms.ChoiceField(label='状态', choices=STATUS_CHOICES, required=False)
    priority = forms.ChoiceField(
        label='优先级',
        choices=[('', '全部优先级'), *Todo.Priority.choices],
        required=False,
    )
    sort = forms.ChoiceField(label='排序', choices=SORT_CHOICES, required=False)

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(user=user).order_by('name')
        self.style_fields()
