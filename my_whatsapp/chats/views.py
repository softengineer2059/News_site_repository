from chats.models import *
from accounts.models import UserStatus
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.db.models import Prefetch, Q, Count, OuterRef, Subquery
from django.db import transaction
from django.utils import timezone
from accounts.models import User
from django.core.paginator import Paginator
import os
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
import magic
from django.views.decorators.http import require_POST
from .services import ChatDeletionService, ChatQueryService


def chat_list_view(request):
    user = request.user

    if not user.is_authenticated:
        return redirect('accounts:login')

    chats = ChatQueryService.get_user_chats(user).prefetch_related(
        'participants', 'messages'
    ).order_by('-updated_at')

    chat_list = []
    for chat in chats:
        if chat.chat_type == 'private':
            other_user = chat.participants.exclude(id=user.id).first()
            chat_name = other_user.username if other_user else f"Chat {chat.id}"
            chat_avatar = other_user.avatar.url if other_user and other_user.avatar else None
            user_id = other_user.id if other_user else None
        else:
            chat_name = chat.name or f"Group {chat.id}"
            chat_avatar = chat.avatar.url if chat.avatar else None
            user_id = None

        last_message = chat.get_last_message(for_user=user)

        chat_list.append({
            'id': chat.id,
            'name': chat_name,
            'avatar': chat_avatar,
            'chat_type': chat.chat_type,
            'updated_at': chat.updated_at,
            'unread_count': chat.get_unread_count(user),
            'last_message': last_message,
            'user_id': user_id,
            'participants_count': chat.participants.count(),
        })

    # Выбранный чат
    chat_id = request.GET.get('chat_id')
    selected_chat = None
    messages = []
    chat_participants = []
    other_user = None

    if chat_id:
        try:
            selected_chat = Chat.objects.get(id=chat_id, participants=user)

            # Проверяем, что чат не удалён у пользователя
            try:
                participant = ChatParticipant.objects.get(chat=selected_chat, user=user)
                if participant.deleted_at:
                    # Восстанавливаем чат при открытии
                    participant.deleted_at = None
                    participant.save(update_fields=['deleted_at'])
            except ChatParticipant.DoesNotExist:
                pass

            messages = ChatQueryService.get_chat_messages(selected_chat, user)

            # Отмечаем прочитанными
            messages.filter(is_read=False).exclude(sender=user).update(is_read=True)

            chat_participants = selected_chat.participants.all()

            if selected_chat.chat_type == 'private':
                other_user = selected_chat.participants.exclude(id=user.id).first()

        except Chat.DoesNotExist:
            selected_chat = None

        # 1. Получаем все контакты пользователя
        contacts = user.contacts.all()

        # 2. Для каждого контакта получаем информацию о чате
        contacts_with_chat = []

        for contact in contacts:
            # Ищем приватный чат с этим контактом
            chat = Chat.objects.filter(
                chat_type='private',
                participants=user
            ).filter(
                participants=contact
            ).first()

            if chat:
                # Считаем непрочитанные сообщения
                unread_count = chat.messages.filter(
                    is_read=False
                ).exclude(
                    sender=user
                ).count()

                # Последнее сообщение
                last_message = chat.messages.first()

                contacts_with_chat.append({
                    'id': contact.id,
                    'username': contact.username,
                    'phone': contact.phone,
                    'avatar': contact.avatar.url if contact.avatar else None,
                    'is_online': contact.is_online,
                    'last_seen': contact.last_seen,
                    'bio': contact.bio,
                    'chat_id': chat.id,
                    'unread_count': unread_count,
                    'last_message': last_message.content if last_message else '',
                    'last_message_time': last_message.created_at if last_message else None,
                    'last_message_sender': last_message.sender.username if last_message else '',
                })
            else:
                # Контакт без чата
                contacts_with_chat.append({
                    'id': contact.id,
                    'username': contact.username,
                    'phone': contact.phone,
                    'avatar': contact.avatar.url if contact.avatar else None,
                    'is_online': contact.is_online,
                    'last_seen': contact.last_seen,
                    'bio': contact.bio,
                    'chat_id': None,
                    'unread_count': 0,
                    'last_message': '',
                    'last_message_time': None,
                    'last_message_sender': '',
                })

        # Сортируем по времени последнего сообщения
        contacts_with_chat.sort(
            key=lambda x: x['last_message_time'] or x['last_seen'] or timezone.now(),
            reverse=True
        )

    # 1. Получаем все контакты пользователя
    contacts = user.contacts.all()

    # 2. Для каждого контакта получаем информацию о чате
    contacts_with_chat = []

    for contact in contacts:
        # Ищем приватный чат с этим контактом
        chat = Chat.objects.filter(
            chat_type='private',
            participants=user
        ).filter(
            participants=contact
        ).first()

        if chat:
            # Считаем непрочитанные сообщения
            unread_count = chat.messages.filter(
                is_read=False
            ).exclude(
                sender=user
            ).count()

            # Последнее сообщение
            last_message = chat.messages.first()

            contacts_with_chat.append({
                'id': contact.id,
                'username': contact.username,
                'phone': contact.phone,
                'avatar': contact.avatar.url if contact.avatar else None,
                'is_online': contact.is_online,
                'last_seen': contact.last_seen,
                'bio': contact.bio,
                'chat_id': chat.id,
                'unread_count': unread_count,
                'last_message': last_message.content if last_message else '',
                'last_message_time': last_message.created_at if last_message else None,
                'last_message_sender': last_message.sender.username if last_message else '',
            })
        else:
            # Контакт без чата
            contacts_with_chat.append({
                'id': contact.id,
                'username': contact.username,
                'phone': contact.phone,
                'avatar': contact.avatar.url if contact.avatar else None,
                'is_online': contact.is_online,
                'last_seen': contact.last_seen,
                'bio': contact.bio,
                'chat_id': None,
                'unread_count': 0,
                'last_message': '',
                'last_message_time': None,
                'last_message_sender': '',
            })

    # Сортируем по времени последнего сообщения
    contacts_with_chat.sort(
        key=lambda x: x['last_message_time'] or x['last_seen'] or timezone.now(),
        reverse=True
    )

    user_status = UserStatus.objects.all().exclude(user=user)

    context = {
        'chats': chat_list,
        'selected_chat': selected_chat,
        'messages': messages,
        'chat_participants': chat_participants,
        'contacts': contacts_with_chat,
        'other_user': other_user,
        'user_status': user_status,
    }
    return render(request, 'chat.html', context)


@login_required
def get_messages_api(request, chat_id):
    """
    API для получения сообщений чата (для AJAX обновления)
    """
    user = request.user
    chat = get_object_or_404(Chat, id=chat_id, participants=user)

    messages = ChatQueryService.get_chat_messages(chat, user)

    """messages = chat.messages.all().select_related(
        'sender'
    ).order_by('created_at')"""

    # Отмечаем как прочитанные
    unread_messages = messages.filter(is_read=False).exclude(sender=user)
    for msg in unread_messages:
        msg.is_read = True
        msg.save(update_fields=['is_read'])

    messages_data = []
    for msg in messages:
        messages_data.append({
            'id': msg.id,
            'sender': msg.sender.username,
            'sender_id': msg.sender.id,
            'content': msg.content,
            'message_type': msg.message_type,
            'created_at': msg.created_at.strftime('%d.%m.%Y %H:%M'),
            'is_read': msg.is_read,
            'is_delivered': msg.is_delivered,
            'is_owner': msg.sender.id == user.id,
            'file_url': msg.file.url if msg.file else None,
        })

    return JsonResponse({
        'messages': messages_data,
        'chat_id': chat_id,
    })


@login_required
def send_message_api(request):
    """
    API для отправки сообщения с поддержкой множественных файлов
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    user = request.user
    chat_id = request.POST.get('chat_id')
    content = request.POST.get('content', '').strip()
    message_type = request.POST.get('message_type', 'text')

    if not chat_id:
        return JsonResponse({'error': 'Chat ID required'}, status=400)

    # Проверяем, есть ли контент или файлы
    files = request.FILES.getlist('file')  # Получаем все файлы
    has_content = bool(content)
    has_files = bool(files)

    if not has_content and not has_files:
        return JsonResponse({'error': 'Content or file required'}, status=400)

    try:
        chat = Chat.objects.get(id=chat_id, participants=user)
    except Chat.DoesNotExist:
        return JsonResponse({'error': 'Chat not found'}, status=404)

    # убедитесь что чат не удалён у пользователя
    try:
        participant = ChatParticipant.objects.get(chat=chat, user=user)
        if participant.deleted_at:
            # Восстанавливаем чат при отправке
            participant.deleted_at = None
            participant.save(update_fields=['deleted_at'])
    except ChatParticipant.DoesNotExist:
        return JsonResponse({'error': 'Вы не участник этого чата'}, status=403)

    # Используем транзакцию для атомарности
    with transaction.atomic():
        # Создаем сообщение
        message = Message.objects.create(
            chat=chat,
            sender=user,
            content=content or '',  # Может быть пустым, если есть файлы
            message_type=message_type,
            is_delivered=True,
        )

        # ============================================
        # ОБРАБОТКА МНОЖЕСТВЕННЫХ ФАЙЛОВ
        # ============================================
        uploaded_files = []
        file_urls = []
        file_names = []
        file_sizes = []

        for file in files:
            # Определяем тип файла
            file_type = detect_file_type(file)

            # Если тип не определен, определяем по расширению
            if not file_type:
                ext = os.path.splitext(file.name)[1].lower()
                if ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg']:
                    file_type = 'image'
                elif ext in ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.csv']:
                    file_type = 'document'
                elif ext in ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv']:
                    file_type = 'video'
                elif ext in ['.mp3', '.wav', '.ogg', '.aac', '.flac']:
                    file_type = 'audio'
                else:
                    file_type = 'document'  # По умолчанию

            # Генерируем уникальное имя файла
            import uuid
            unique_filename = f"{uuid.uuid4().hex}_{file.name}"

            # Сохраняем файл
            file_path = default_storage.save(
                f'chat_files/{unique_filename}',
                ContentFile(file.read())
            )

            uploaded_files.append({
                'path': file_path,
                'type': file_type,
                'name': file.name,
                'size': file.size
            })

            file_urls.append(default_storage.url(file_path))
            file_names.append(file.name)
            file_sizes.append(file.size)

        # Сохраняем информацию о файлах в сообщении
        # Если есть файлы, сохраняем первый как основной (для обратной совместимости)
        if uploaded_files:
            first_file = uploaded_files[0]
            message.file = first_file['path']
            message.message_type = first_file['type']

            # Сохраняем список всех файлов в content (если нужно)
            # Можно создать отдельную модель для вложений, но пока храним в JSON
            import json
            message._file_list = json.dumps(uploaded_files)  # Временно храним

        # Если нет контента, но есть файлы - контент пустой
        if not content and uploaded_files:
            message.content = ''  # Оставляем пустым

        message.save()

        # Обновляем время чата
        chat.updated_at = timezone.now()
        chat.save(update_fields=['updated_at'])

        # Создаем статусы для всех участников
        for participant in chat.participants.all():
            MessageStatus.objects.create(
                message=message,
                user=participant,
                is_read=participant == user
            )

        # ============================================
        # ФОРМИРУЕМ ОТВЕТ
        # ============================================
        response_data = {
            'success': True,
            'message_id': message.id,
            'sender': user.username,
            'content': message.content,
            'message_type': message.message_type,
            'created_at': message.created_at.strftime('%d.%m.%Y %H:%M'),
            'files': []  # Список всех файлов
        }

        # Добавляем информацию о всех файлах
        for uploaded in uploaded_files:
            response_data['files'].append({
                'url': default_storage.url(uploaded['path']),
                'name': uploaded['name'],
                'size': uploaded['size'],
                'type': uploaded['type']
            })

        # Для обратной совместимости добавляем первый файл как основной
        if uploaded_files:
            first = uploaded_files[0]
            response_data['file_url'] = default_storage.url(first['path'])
            response_data['file_name'] = first['name']
            response_data['file_size'] = first['size']

    return JsonResponse(response_data)


def detect_file_type(file):
    """
    Определяет тип файла по его содержимому
    """
    try:
        # Читаем первые 2048 байт для определения типа
        file.seek(0)
        file_data = file.read(2048)
        file.seek(0)

        mime = magic.from_buffer(file_data, mime=True)

        if mime:
            if mime.startswith('image/'):
                return 'image'
            elif mime.startswith('video/'):
                return 'video'
            elif mime.startswith('audio/'):
                return 'audio'
            elif mime.startswith('text/') or mime in ['application/pdf', 'application/msword',
                                                      'application/vnd.openxmlformats-officedocument.wordprocessingml.document']:
                return 'document'
    except:
        pass

    return None


@login_required
def create_private_chat(request, user_id):
    user = request.user
    other_user = get_object_or_404(User, id=user_id)

    if user == other_user:
        return redirect('chats:chat_list')

    chat = Chat.objects.filter(
        chat_type='private',
        participants=user
    ).filter(
        participants=other_user
    ).first()

    if not chat:
        # Создаём чат
        chat = Chat.objects.create(chat_type='private')
        # 👇 add() сам создаст записи в ChatParticipant (через through)
        chat.participants.add(user, other_user)
    else:
        # Восстанавливаем чат у обоих пользователей
        ChatParticipant.objects.filter(
            chat=chat, user__in=[user, other_user]
        ).update(deleted_at=None, cleared_at=None)

    return redirect(f'/?chat_id={chat.id}')


@login_required
def create_group_chat(request):
    """
    Создание группового чата
    """
    if request.method == 'POST':
        user = request.user
        name = request.POST.get('name', '').strip()
        participant_ids = request.POST.getlist('participants')
        avatar = request.FILES.get('avatar')

        # Валидация
        if not name:
            return JsonResponse({'error': 'Название группы обязательно'}, status=400)

        if len(participant_ids) < 1:
            return JsonResponse({'error': 'Выберите хотя бы одного участника'}, status=400)

        # Проверяем, что пользователь не выбрал себя
        if str(user.id) in participant_ids:
            return JsonResponse({'error': 'Вы не можете добавить себя в группу'}, status=400)

        try:
            with transaction.atomic():
                # Создаем групповой чат
                chat = Chat.objects.create(
                    chat_type='group',
                    name=name,
                    admin=user,
                )

                if avatar:
                    chat.avatar = avatar
                    chat.save()

                # Добавляем создателя
                chat.participants.add(user)

                # Добавляем участников
                for pid in participant_ids:
                    try:
                        participant = User.objects.get(id=pid)
                        if participant != user:  # Исключаем создателя
                            chat.participants.add(participant)
                    except User.DoesNotExist:
                        continue

                # Создаем системное сообщение о создании группы
                system_message = Message.objects.create(
                    chat=chat,
                    sender=user,
                    content=f'Группа "{name}" создана. Участников: {chat.participants.count()}',
                    message_type='text',
                    is_delivered=True,
                    is_read=True
                )

                # Отмечаем системное сообщение как прочитанное для всех
                for participant in chat.participants.all():
                    MessageStatus.objects.create(
                        message=system_message,
                        user=participant,
                        is_read=True,
                        read_at=timezone.now()
                    )

                return JsonResponse({
                    'success': True,
                    'chat_id': chat.id,
                    'chat_name': chat.name,
                    'redirect_url': f'/?chat_id={chat.id}'
                })

        except Exception as e:
            return JsonResponse({'error': f'Ошибка создания группы: {str(e)}'}, status=500)

    # GET запрос - показываем форму
    # Получаем всех пользователей, кроме текущего
    users = User.objects.exclude(id=request.user.id).order_by('username')

    context = {
        'users': users,
        'current_user': request.user,
    }

    return render(request, 'create_group.html', context)


@login_required
def group_info_view(request, chat_id):
    """
    Информация о группе и управление участниками
    """
    chat = get_object_or_404(Chat, id=chat_id, chat_type='group')
    user = request.user

    # Проверяем, является ли пользователь участником
    if not chat.participants.filter(id=user.id).exists():
        return redirect('chat_list')

    # Проверяем, является ли пользователь администратором
    is_admin = chat.admin == user

    if request.method == 'POST':
        action = request.POST.get('action')

        # ===== ДОБАВЛЕНИЕ УЧАСТНИКА (только для админа) =====
        if action == 'add_participant':
            if not is_admin:
                return JsonResponse({'error': 'Только администратор может добавлять участников'}, status=403)

            user_id = request.POST.get('user_id')
            try:
                new_user = User.objects.get(id=user_id)
                if chat.participants.filter(id=new_user.id).exists():
                    return JsonResponse({'error': 'Пользователь уже в группе'}, status=400)

                chat.participants.add(new_user)
                ChatParticipant.objects.create(chat=chat, user=new_user, is_active=True)

                # Системное сообщение
                system_msg = Message.objects.create(
                    chat=chat,
                    sender=user,
                    content=f'{new_user.username} добавлен(а) в группу',
                    message_type='text',
                    is_delivered=True
                )
                for participant in chat.participants.all():
                    MessageStatus.objects.create(
                        message=system_msg,
                        user=participant,
                        is_read=participant == user
                    )

                return JsonResponse({'success': True})
            except User.DoesNotExist:
                return JsonResponse({'error': 'Пользователь не найден'}, status=404)

        # ===== УДАЛЕНИЕ УЧАСТНИКА (только для админа) =====
        elif action == 'remove_participant':
            if not is_admin:
                return JsonResponse({'error': 'Только администратор может удалять участников'}, status=403)

            user_id = request.POST.get('user_id')
            if int(user_id) == user.id:
                return JsonResponse({'error': 'Вы не можете удалить себя'}, status=400)

            try:
                removed_user = User.objects.get(id=user_id)
                if chat.participants.filter(id=removed_user.id).exists():
                    chat.participants.remove(removed_user)
                    ChatParticipant.objects.filter(chat=chat, user=removed_user).delete()

                    # Системное сообщение
                    system_msg = Message.objects.create(
                        chat=chat,
                        sender=user,
                        content=f'{removed_user.username} удален(а) из группы',
                        message_type='text',
                        is_delivered=True
                    )
                    for participant in chat.participants.all():
                        MessageStatus.objects.create(
                            message=system_msg,
                            user=participant,
                            is_read=participant == user
                        )

                    return JsonResponse({'success': True})
            except User.DoesNotExist:
                return JsonResponse({'error': 'Пользователь не найден'}, status=404)

        # ===== ИЗМЕНЕНИЕ НАЗВАНИЯ (только для админа) =====
        elif action == 'rename_group':
            if not is_admin:
                return JsonResponse({'error': 'Только администратор может изменять название'}, status=403)

            new_name = request.POST.get('name', '').strip()
            if new_name:
                chat.name = new_name
                chat.save()
                return JsonResponse({'success': True, 'new_name': new_name})
            return JsonResponse({'error': 'Имя не может быть пустым'}, status=400)

        # ===== ВЫХОД ИЗ ГРУППЫ =====
        elif action == 'leave_group':
            return handle_leave_group(chat, user)

        # ===== ПЕРЕДАЧА ПРАВ АДМИНИСТРАТОРА =====
        elif action == 'transfer_admin':
            if not is_admin:
                return JsonResponse({'error': 'Только администратор может передавать права'}, status=403)

            new_admin_id = request.POST.get('new_admin_id')
            try:
                new_admin = User.objects.get(id=new_admin_id)
                if not chat.participants.filter(id=new_admin.id).exists():
                    return JsonResponse({'error': 'Пользователь не состоит в группе'}, status=400)

                chat.admin = new_admin
                chat.save()

                # Системное сообщение
                system_msg = Message.objects.create(
                    chat=chat,
                    sender=user,
                    content=f'Администратором группы стал {new_admin.username}',
                    message_type='text',
                    is_delivered=True
                )
                for participant in chat.participants.all():
                    MessageStatus.objects.create(
                        message=system_msg,
                        user=participant,
                        is_read=participant == user
                    )

                return JsonResponse({'success': True})
            except User.DoesNotExist:
                return JsonResponse({'error': 'Пользователь не найден'}, status=404)

    # GET запрос - показываем информацию
    participants = chat.participants.all().order_by('username')
    available_users = User.objects.exclude(
        id__in=chat.participants.values_list('id', flat=True)
    ).exclude(
        id=user.id
    ).order_by('username')

    # Получаем следующего администратора (первого добавленного после создателя)
    next_admin = None
    if is_admin:
        # Находим первого участника, добавленного после создателя
        first_participant = ChatParticipant.objects.filter(
            chat=chat
        ).exclude(
            user=chat.admin
        ).order_by('joined_at').first()
        if first_participant:
            next_admin = first_participant.user

    context = {
        'chat': chat,
        'participants': participants,
        'available_users': available_users,
        'current_user': user,
        'is_admin': is_admin,
        'next_admin': next_admin,
    }

    return render(request, 'group_info.html', context)


def handle_leave_group(chat, user):
    """
    Обработка выхода из группы
    """
    is_admin = chat.admin == user

    # Если пользователь - администратор
    if is_admin:
        # Находим следующего администратора
        next_admin = ChatParticipant.objects.filter(
            chat=chat
        ).exclude(
            user=user
        ).order_by('joined_at').first()

        if next_admin:
            # Передаем права администратора
            chat.admin = next_admin.user
            chat.save()

            # Системное сообщение
            system_msg = Message.objects.create(
                chat=chat,
                sender=user,
                content=f'{user.username} покинул(а) группу. Новый администратор: {next_admin.user.username}',
                message_type='text',
                is_delivered=True
            )
            for participant in chat.participants.all():
                MessageStatus.objects.create(
                    message=system_msg,
                    user=participant,
                    is_read=participant == user
                )
        else:
            # Если в группе только админ - удаляем группу
            chat.delete()
            return JsonResponse({'success': True, 'deleted': True})

    # Удаляем пользователя из группы
    chat.participants.remove(user)
    ChatParticipant.objects.filter(chat=chat, user=user).delete()

    # Системное сообщение (если группа не удалена)
    if chat.pk:
        system_msg = Message.objects.create(
            chat=chat,
            sender=user,
            content=f'{user.username} покинул(а) группу',
            message_type='text',
            is_delivered=True
        )
        for participant in chat.participants.all():
            MessageStatus.objects.create(
                message=system_msg,
                user=participant,
                is_read=participant == user
            )

    return JsonResponse({'success': True, 'deleted': False})


@login_required
def delete_group(request, chat_id):
    """
    Удаление группы (только для администратора)
    """
    chat = get_object_or_404(Chat, id=chat_id, chat_type='group')
    user = request.user

    # Проверяем, является ли пользователь администратором
    if chat.admin != user:
        return JsonResponse({'error': 'Только администратор может удалить группу'}, status=403)

    # Полностью удаляем группу со всеми сообщениями
    chat.delete()

    return JsonResponse({'success': True})


@login_required
def search_view(request):
    """
    Страница поиска
    """
    return render(request, 'chats/search.html')


@login_required
def search_api(request):
    """
    API для поиска по чатам, сообщениям и контактам
    """
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    query = request.GET.get('q', '').strip()
    if not query:
        return JsonResponse({'error': 'Search query required'}, status=400)

    user = request.user

    # Получаем все чаты пользователя
    user_chats = Chat.objects.filter(participants=user)

    # ================================================
    # 1. ПОИСК ПО КОНТАКТАМ (username, phone)
    # ================================================
    contact_results = []

    # Ищем контакты пользователя
    contacts = user.contacts.filter(
        Q(username__icontains=query) |
        Q(phone__icontains=query) |
        Q(email__icontains=query) |
        Q(first_name__icontains=query) |
        Q(last_name__icontains=query)
    ).distinct()

    for contact in contacts:
        # Находим чат с этим контактом
        chat = Chat.objects.filter(
            chat_type='private',
            participants=user
        ).filter(
            participants=contact
        ).first()

        contact_results.append({
            'type': 'contact',
            'id': contact.id,
            'username': contact.username,
            'phone': contact.phone,
            'email': contact.email,
            'avatar': contact.avatar.url if contact.avatar else None,
            'is_online': contact.is_online,
            'chat_id': chat.id if chat else None,
            'last_seen': contact.last_seen,
            'bio': contact.bio,
        })

    # ================================================
    # 2. ПОИСК ПО СООБЩЕНИЯМ
    # ================================================
    message_results = []

    # Ищем сообщения в чатах пользователя
    messages = Message.objects.filter(
        chat__in=user_chats
    ).filter(
        Q(content__icontains=query) |
        Q(file__icontains=query)
    ).select_related(
        'chat', 'sender'
    ).order_by('-created_at')[:50]  # Ограничиваем 50 результатами

    for msg in messages:
        # Получаем информацию о чате
        chat = msg.chat
        chat_name = chat.name

        # Для приватных чатов получаем имя собеседника
        if chat.chat_type == 'private':
            other_user = chat.participants.exclude(id=user.id).first()
            if other_user:
                chat_name = other_user.username
                chat_avatar = other_user.avatar.url if other_user.avatar else None
            else:
                chat_name = f"Чат #{chat.id}"
                chat_avatar = None
        else:
            chat_avatar = chat.avatar.url if chat.avatar else None

        # Находим позицию вхождения в сообщении для подсветки
        content_preview = msg.content
        position = content_preview.lower().find(query.lower())

        if position != -1:
            # Показываем контекст вокруг найденного слова
            start = max(0, position - 30)
            end = min(len(content_preview), position + len(query) + 30)
            preview = content_preview[start:end]
            if start > 0:
                preview = '...' + preview
            if end < len(content_preview):
                preview = preview + '...'
        else:
            preview = content_preview[:100] + ('...' if len(content_preview) > 100 else '')

        message_results.append({
            'type': 'message',
            'id': msg.id,
            'chat_id': chat.id,
            'chat_name': chat_name,
            'chat_avatar': chat_avatar,
            'chat_type': chat.chat_type,
            'sender': msg.sender.username,
            'content_preview': preview,
            'content': msg.content,
            'message_type': msg.message_type,
            'file_url': msg.file.url if msg.file else None,
            'created_at': msg.created_at,
            'has_reply': bool(msg.reply_to),
            'is_owner': msg.sender == user,
        })

    # ================================================
    # 3. ПОИСК ПО НАЗВАНИЯМ ГРУПП
    # ================================================
    group_results = []

    groups = user_chats.filter(
        chat_type='group'
    ).filter(
        Q(name__icontains=query)
    ).annotate(
        participants_count=Subquery(
            ChatParticipant.objects.filter(
                chat=OuterRef('pk')
            ).values('chat').annotate(
                count=Count('id')
            ).values('count')[:1]
        )
    ).order_by('-updated_at')

    for group in groups:
        group_results.append({
            'type': 'group',
            'id': group.id,
            'name': group.name,
            'avatar': group.avatar.url if group.avatar else None,
            'participants_count': group.participants.count(),
            'updated_at': group.updated_at,
            'last_message': group.get_last_message(),
        })

    # ================================================
    # 4. ФОРМИРУЕМ ОТВЕТ
    # ================================================

    # Сортируем результаты по времени
    all_results = {
        'contacts': contact_results,
        'messages': message_results,
        'groups': group_results,
        'total': len(contact_results) + len(message_results) + len(group_results),
        'query': query,
    }

    return JsonResponse(all_results)


@login_required
def search_view(request):
    """
    Страница поиска
    """
    return render(request, 'search.html')


@login_required
def search_messages_api(request):
    #API для поиска только по сообщениям с пагинацией
    if request.method != 'GET':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    query = request.GET.get('q', '').strip()
    chat_id = request.GET.get('chat_id')
    page = int(request.GET.get('page', 1))
    per_page = int(request.GET.get('per_page', 20))

    if not query:
        return JsonResponse({'error': 'Search query required'}, status=400)

    user = request.user

    # Базовый запрос
    messages_qs = Message.objects.filter(
        chat__participants=user
    ).filter(
        content__icontains=query
    ).select_related(
        'chat', 'sender'
    ).order_by('-created_at')

    # Фильтр по чату
    if chat_id:
        messages_qs = messages_qs.filter(chat_id=chat_id)

    # Пагинация
    paginator = Paginator(messages_qs, per_page)
    try:
        page_obj = paginator.page(page)
    except:
        return JsonResponse({'error': 'Invalid page'}, status=400)

    results = []
    for msg in page_obj:
        results.append({
            'id': msg.id,
            'chat_id': msg.chat.id,
            'chat_name': msg.chat.name if msg.chat.name else f"Чат #{msg.chat.id}",
            'sender': msg.sender.username,
            'content': msg.content,
            'created_at': msg.created_at.strftime('%d.%m.%Y %H:%M'),
            'file_url': msg.file.url if msg.file else None,
        })

    return JsonResponse({
        'results': results,
        'total': paginator.count,
        'page': page,
        'total_pages': paginator.num_pages,
        'has_next': page_obj.has_next(),
        'has_previous': page_obj.has_previous(),
    })


@login_required
@require_POST
def delete_chat_view(request, chat_id):
    """Удалить чат для текущего пользователя"""
    chat = get_object_or_404(Chat, id=chat_id, participants=request.user)
    result = ChatDeletionService.delete_chat_for_user(chat, request.user)

    if result['success']:
        return JsonResponse({
            'success': True,
            'message': 'Чат удалён',
            'deleted_completely': result.get('deleted_completely', False),
        })
    return JsonResponse(result, status=400)


@login_required
@require_POST
def clear_chat_view(request, chat_id):
    """Очистить историю чата у пользователя"""
    chat = get_object_or_404(Chat, id=chat_id, participants=request.user)
    result = ChatDeletionService.clear_chat_history(chat, request.user)
    return JsonResponse(result)


@login_required
@require_POST
def delete_message_view(request, message_id):
    """Удалить сообщение"""
    message = get_object_or_404(Message, id=message_id)

    # Проверка: пользователь должен быть участником чата
    if not message.chat.participants.filter(id=request.user.id).exists():
        return JsonResponse({'error': 'Нет доступа'}, status=403)

    result = ChatDeletionService.delete_message(message, request.user)
    return JsonResponse(result)


def test(request):
    return render(request, 'chat.html')