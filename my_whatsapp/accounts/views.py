from django.views.generic import ListView, FormView, View
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import reverse, reverse_lazy
from .forms import *
from .models import *
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, update_session_auth_hash
from django.views.decorators.csrf import csrf_protect
from django.http import JsonResponse
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from .forms import UserRegistrationForm
from django.contrib.auth.mixins import LoginRequiredMixin
import re, os
from django.db.models import Q
from django.db.models.signals import pre_delete
from django.core.files.storage import default_storage
from django.dispatch import receiver
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.contrib import messages
from .models import UserStatus


@login_required
def create_user_status(request):
    if request.method == 'POST':
        status_type = request.POST.get('status_type', 'text')
        content = request.POST.get('content', '').strip()
        media = request.FILES.get('media')

        # Базовая валидация
        if status_type == 'text' and not content:
            messages.error(request, 'Введите текст для текстового статуса.')
            return redirect('create_user_status')

        if status_type in ['image', 'video'] and not media:
            messages.error(request, 'Загрузите медиафайл для выбранного типа статуса.')
            return redirect('create_user_status')

        with transaction.atomic():
            # Находим все предыдущие статусы пользователя
            old_statuses = UserStatus.objects.filter(user=request.user)

            # Удаляем физические файлы с диска, чтобы не засорять хранилище
            for old_status in old_statuses:
                if old_status.media:
                    old_status.media.delete(save=False)

            # Удаляем записи из базы данных
            old_statuses.delete()

            # Создаем новый статус (expires_at заполнится автоматически в методе save модели)
            UserStatus.objects.create(
                user=request.user,
                status_type=status_type,
                content=content,
                media=media if status_type in ['image', 'video'] else None
            )

        messages.success(request, 'Ваш статус успешно обновлен!')
        # Укажите имя вашего URL, куда перенаправить пользователя после создания (например, список чатов)
        return redirect('chats:chat_list')

        # Получаем текущий активный статус, если он есть, для отображения предупреждения
    current_status = UserStatus.objects.filter(user=request.user).first()

    return render(request, 'create_user_status.html', {
        'current_status': current_status
    })


class Account(ListView):
    model = User
    template_name = "profile.html"


class Login(LoginView):

    form_class = LoginForm
    template_name = 'login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse('chats:chat_list')


class Logout(LogoutView):

    next_page = "chats:chat_list"


@csrf_protect
def register_view(request):
    """
    Регистрация нового пользователя
    """
    if request.user.is_authenticated:
        return redirect('chats:chat_list')

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, request.FILES)

        if form.is_valid():
            try:
                # Сохраняем пользователя
                user = form.save()

                # Автоматически логиним пользователя после регистрации
                login(request, user)

                messages.success(request, f'Добро пожаловать, {user.username}!')

                # Перенаправляем на главную страницу чата
                return redirect('chats:chat_list')

            except IntegrityError as e:
                messages.error(request,
                               'Ошибка при создании пользователя. Возможно, такой пользователь уже существует.')
                return render(request, 'accounts/register.html', {'form': form})
            except Exception as e:
                messages.error(request, f'Произошла ошибка: {str(e)}')
                return render(request, 'accounts/register.html', {'form': form})
        else:
            # Выводим ошибки формы
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')

            return render(request, 'accounts/register.html', {'form': form})

    else:
        form = UserRegistrationForm()

    context = {
        'form': form,
        'title': 'Регистрация'
    }

    return render(request, 'register.html', context)


def register_api_view(request):
    """
    API для регистрации пользователя (для AJAX)
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    if request.user.is_authenticated:
        return JsonResponse({'error': 'Вы уже авторизованы'}, status=400)

    form = UserRegistrationForm(request.POST, request.FILES)

    if form.is_valid():
        try:
            user = form.save()

            # Автоматически логиним пользователя
            login(request, user)

            return JsonResponse({
                'success': True,
                'message': f'Добро пожаловать, {user.username}!',
                'redirect_url': reverse_lazy('chats:chat_list')
            })

        except IntegrityError:
            return JsonResponse({
                'success': False,
                'error': 'Пользователь с такими данными уже существует'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'success': False,
                'error': str(e)
            }, status=500)

    else:
        # Собираем ошибки формы
        errors = {}
        for field, field_errors in form.errors.items():
            errors[field] = list(field_errors)

        return JsonResponse({
            'success': False,
            'errors': errors
        }, status=400)


def check_availability(request):
    """
    Проверка доступности username, email, phone (для AJAX)
    """
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    field = request.GET.get('field')
    value = request.GET.get('value')

    if not field or not value:
        return JsonResponse({'error': 'Missing parameters'}, status=400)

    is_available = False
    message = ''

    try:
        if field == 'username':
            is_available = not User.objects.filter(username__iexact=value).exists()
            message = 'Имя пользователя доступно' if is_available else 'Имя пользователя уже занято'
        elif field == 'email':
            try:
                validate_email(value)
                is_available = not User.objects.filter(email=value).exists()
                message = 'Email доступен' if is_available else 'Email уже используется'
            except ValidationError:
                is_available = False
                message = 'Некорректный email'
        elif field == 'phone':
            # Очищаем номер
            clean_phone = re.sub(r'[^\d+]', '', value)
            if len(re.sub(r'\D', '', clean_phone)) >= 10:
                is_available = not User.objects.filter(phone=clean_phone).exists()
                message = 'Номер доступен' if is_available else 'Номер уже используется'
            else:
                is_available = False
                message = 'Некорректный номер'
        else:
            return JsonResponse({'error': 'Invalid field'}, status=400)

        return JsonResponse({
            'is_available': is_available,
            'message': message
        })

    except Exception as e:
        return JsonResponse({
            'error': str(e)
        }, status=500)


######################## Страница редактирования пользователя ########################

@login_required
def change_base_info(request):
    if request.method == 'POST':
        form = UserUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
        else:
            print(form.errors)
    else:
        form = UserUpdateForm(instance=request.user)
    return redirect('accounts:profile')


class ChangePasswordView(LoginRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        current_password = request.POST.get('current_password')
        new_password1 = request.POST.get('new_password1')
        new_password2 = request.POST.get('new_password2')

        if not request.user.check_password(current_password):
            messages.error(request, 'Не правильно введен текущий пароль')
            return redirect('profile')

        elif new_password1 != new_password2:
            messages.error(request, 'Пароли введеные в поле 1 и 2 не совпадают')

        elif len(new_password1) < 8:
            messages.error(request, 'Пароль должен содержать не менее 8 символов')
            return redirect('profile')

        else:
            request.user.set_password(new_password1)
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, 'Пароль успешно изменен!')

        return redirect('accounts:profile')


@login_required
def upload_avatar_image(request):
    """Загрузка/замена аватарки пользователя"""
    if request.method == 'POST' and request.FILES.get('image'):
        user = request.user
        new_image = request.FILES['image']

        # Валидация файла
        # Проверка размера (максимум 5MB)
        if new_image.size > 5 * 1024 * 1024:
            messages.error(request, 'Файл слишком большой. Максимум 5MB.')
            return redirect('accounts:profile')

        # Проверка типа файла
        allowed_types = ['image/jpeg', 'image/png', 'image/gif', 'image/webp']
        if new_image.content_type not in allowed_types:
            messages.error(request, 'Недопустимый формат. Разрешены: JPG, PNG, GIF, WEBP.')
            return redirect('accounts:profile')

        # Удаляем старую аватарку, если она существует
        if user.avatar:
            try:
                # Удаляем файл из файловой системы
                if os.path.isfile(user.avatar.path):
                    os.remove(user.avatar.path)
            except Exception as e:
                print(f"Ошибка удаления старого файла: {e}")

            # Очищаем поле avatar у пользователя
            user.avatar = None
            user.save(update_fields=['avatar'])

        # Присваиваем новую аватарку и сохраняем
        user.avatar = new_image
        user.save(update_fields=['avatar'])

        messages.success(request, 'Аватар успешно обновлен!')
        return redirect('accounts:profile')

    messages.error(request, 'Файл не выбран или неверный запрос.')
    return redirect('accounts:profile')


@login_required
def contacts_view(request):
    """Страница со списком контактов"""
    user = request.user
    contacts = User.objects.all().order_by('username')
    all_users = User.objects.exclude(id=user.id).exclude(
        id__in=contacts.values_list('id', flat=True)
    ).order_by('username')

    context = {
        'contacts': contacts,
        'all_users': all_users,
    }
    return render(request, 'contacts.html', context)


@login_required
def add_contact(request, user_id):
    """Добавить пользователя в контакты"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    user = request.user
    target_user = get_object_or_404(User, id=user_id)

    if target_user == user:
        return JsonResponse({'error': 'Нельзя добавить себя в контакты'}, status=400)

    if user.contacts.filter(id=target_user.id).exists():
        return JsonResponse({'error': 'Пользователь уже в контактах'}, status=400)

    user.contacts.add(target_user)

    return JsonResponse({
        'success': True,
        'message': f'{target_user.username} добавлен в контакты',
        'contact': {
            'id': target_user.id,
            'username': target_user.username,
            'avatar': target_user.avatar.url if target_user.avatar else None,
        }
    })


@login_required
def remove_contact(request, user_id):
    """Удалить пользователя из контактов"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    user = request.user
    target_user = get_object_or_404(User, id=user_id)

    if not user.contacts.filter(id=target_user.id).exists():
        return JsonResponse({'error': 'Пользователя нет в контактах'}, status=400)

    user.contacts.remove(target_user)

    return JsonResponse({
        'success': True,
        'message': f'{target_user.username} удален из контактов',
    })


@login_required
def search_users_api(request):
    """API для поиска пользователей по username/phone/email"""
    query = request.GET.get('q', '').strip()
    if len(query) < 2:
        return JsonResponse({'users': []})

    user = request.user
    users = User.objects.filter(
        Q(username__icontains=query) |
        Q(phone__icontains=query) |
        Q(email__icontains=query) |
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query)
    ).exclude(id=user.id)[:20]

    contact_ids = set(user.contacts.values_list('id', flat=True))

    result = []
    for u in users:
        result.append({
            'id': u.id,
            'username': u.username,
            'phone': u.phone,
            'avatar': u.avatar.url if u.avatar else None,
            'is_contact': u.id in contact_ids,
            'is_online': u.is_online,
        })

    return JsonResponse({'users': result})


"""@receiver(pre_delete, sender=User)
def delete_avatar_file(sender, instance, **kwargs):
    if instance.avatar:
        instance.avatar.delete(save=False)"""