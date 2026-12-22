from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django import forms
from django.core.validators import RegexValidator
from .models import User
import re


class UserRegistrationForm(UserCreationForm):
    """
    Форма регистрации пользователя с кастомными полями
    """
    phone = forms.CharField(
        max_length=15,
        required=True,
        validators=[
            RegexValidator(
                regex=r'^\+?[0-9]{10,15}$',
                message='Введите корректный номер телефона (только цифры, можно с +)'
            )
        ],
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+7 (XXX) XXX-XX-XX',
            'id': 'phone-input'
        })
    )

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'example@mail.com'
        })
    )

    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите имя пользователя'
        })
    )

    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите пароль'
        }),
        help_text='Пароль должен содержать минимум 8 символов'
    )

    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Повторите пароль'
        })
    )

    avatar = forms.ImageField(
        required=False,
        widget=forms.FileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*'
        })
    )

    bio = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Расскажите о себе...'
        })
    )

    class Meta:
        model = User
        fields = ['username', 'email', 'phone', 'password1', 'password2', 'avatar', 'bio']

    def clean_username(self):
        """Проверка уникальности username"""
        username = self.cleaned_data.get('username')
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError('Пользователь с таким именем уже существует')
        return username

    def clean_phone(self):
        """Очистка и проверка номера телефона"""
        phone = self.cleaned_data.get('phone')
        # Удаляем все нецифровые символы, кроме +
        phone = re.sub(r'[^\d+]', '', phone)

        # Проверяем, что номер не слишком короткий
        digits_only = re.sub(r'\D', '', phone)
        if len(digits_only) < 10:
            raise ValidationError('Номер телефона слишком короткий')

        # Проверяем уникальность
        if User.objects.filter(phone=phone).exists():
            raise ValidationError('Пользователь с таким номером телефона уже существует')

        return phone

    def clean_email(self):
        """Проверка уникальности email"""
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError('Пользователь с таким email уже существует')
        return email

    def clean(self):
        """Общая валидация формы"""
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')

        if password1 and password2 and password1 != password2:
            raise ValidationError('Пароли не совпадают')

        return cleaned_data

    def save(self, commit=True):
        """Сохранение пользователя"""
        user = super().save(commit=False)
        user.phone = self.cleaned_data['phone']
        user.email = self.cleaned_data['email']
        user.bio = self.cleaned_data.get('bio', '')

        if self.cleaned_data.get('avatar'):
            user.avatar = self.cleaned_data['avatar']

        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(label='Логин', widget=forms.TextInput(attrs={'class': 'form-control'}))
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput(attrs={'class': 'form-control'}))

    error_messages = {
        'invalid_login': "Неверный логин или пароль. Обратите внимание, что оба поля могут быть чувствительны к регистру.",
        'inactive': "Этот аккаунт неактивен.",
    }


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'username']

    def __init__(self, *args, **kwargs):
        super(UserUpdateForm, self).__init__(*args, **kwargs)
        self.fields['username'].required = False
        self.fields['email'].requred = False

    def clean(self):
        cleaned_data = super().clean()
        first_name = cleaned_data.get('first_name', '').strip()
        last_name = cleaned_data.get('last_name', '').strip()
        username = cleaned_data.get('username', '').strip()
        email = cleaned_data.get('email', '').strip()

        if not first_name:
            raise forms.ValidationError('First name is required')
        if not last_name:
            raise forms.ValidationError('Last name is required')

        return cleaned_data