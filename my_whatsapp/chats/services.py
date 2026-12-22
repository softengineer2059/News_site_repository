from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone
from .models import *
from accounts.models import User


class ChatService:

    @staticmethod
    def get_or_create_private_chat(user1, user2):
        """Получить или создать приватный чат между двумя пользователями"""
        chat = Chat.objects.filter(
            chat_type='private',
            participants=user1
        ).filter(
            participants=user2
        ).distinct().first()

        if not chat:
            with transaction.atomic():
                chat = Chat.objects.create(chat_type='private')
                chat.participants.add(user1, user2)

                # Создаем записи участников
                ChatParticipant.objects.create(chat=chat, user=user1)
                ChatParticipant.objects.create(chat=chat, user=user2)

        return chat

    @staticmethod
    def create_group_chat(name, creator, participants_list):
        """Создать групповой чат"""
        with transaction.atomic():
            chat = Chat.objects.create(
                chat_type='group',
                name=name
            )
            chat.participants.add(creator, *participants_list)

            # Добавляем всех участников
            ChatParticipant.objects.create(chat=chat, user=creator)
            for user in participants_list:
                ChatParticipant.objects.create(chat=chat, user=user)

        return chat

    @staticmethod
    def send_message(chat_id, sender_id, content, message_type='text', reply_to_id=None):
        """Отправить сообщение"""
        chat = Chat.objects.get(id=chat_id)
        sender = User.objects.get(id=sender_id)

        with transaction.atomic():
            message = Message.objects.create(
                chat=chat,
                sender=sender,
                content=content,
                message_type=message_type,
                reply_to_id=reply_to_id
            )

            # Обновляем время чата
            chat.updated_at = timezone.now()
            chat.save(update_fields=['updated_at'])

            # Создаем статусы для всех участников кроме отправителя
            other_participants = chat.participants.exclude(id=sender_id)
            for participant in other_participants:
                MessageStatus.objects.create(
                    message=message,
                    user=participant,
                    is_read=False
                )

            # Для отправителя сообщение считается прочитанным
            MessageStatus.objects.create(
                message=message,
                user=sender,
                is_read=True,
                read_at=timezone.now()
            )

        return message

    @staticmethod
    def mark_as_read(message_id, user_id):
        """Отметить сообщение как прочитанное"""
        message = Message.objects.get(id=message_id)
        user = User.objects.get(id=user_id)

        status, created = MessageStatus.objects.get_or_create(
            message=message,
            user=user,
            defaults={'is_read': False}
        )

        if not status.is_read:
            status.is_read = True
            status.read_at = timezone.now()
            status.save()

        return status

    @staticmethod
    def get_user_chats(user_id, limit=50):
        """Получить чаты пользователя с последним сообщением"""
        user = User.objects.get(id=user_id)

        chats = user.chats.prefetch_related(
            'messages'
        ).annotate(
            unread_count=Count(
                'messages',
                filter=~Q(messages__sender=user) & Q(messages__statuses__is_read=False)
            )
        ).order_by('-updated_at')[:limit]

        result = []
        for chat in chats:
            last_message = chat.messages.first()
            result.append({
                'chat': chat,
                'last_message': last_message,
                'unread_count': chat.unread_count
            })

        return result


class ChatDeletionService:
    """Сервис для удаления чатов и сообщений"""

    @staticmethod
    @transaction.atomic
    def delete_chat_for_user(chat, user):
        """
        Удалить чат для одного пользователя.
        - Чат скрывается у пользователя (deleted_at в ChatParticipant)
        - Сообщения пользователя в этом чате soft-delete для всех
        - Если пользователь единственный участник — чат удаляется полностью
        """
        # Проверяем, что пользователь участник
        try:
            participant = ChatParticipant.objects.get(chat=chat, user=user)
        except ChatParticipant.DoesNotExist:
            return {'success': False, 'error': 'Вы не участник этого чата'}

        # Проверяем, сколько активных участников
        active_participants = chat.participants.filter(
            chatparticipant__deleted_at__isnull=True
        ).count() if False else ChatParticipant.objects.filter(
            chat=chat, deleted_at__isnull=True
        ).count()

        # Если пользователь единственный активный — удаляем чат полностью
        if active_participants <= 1:
            # Удаляем все файлы сообщений
            for msg in chat.messages.all():
                if msg.file:
                    try:
                        msg.file.delete(save=False)
                    except Exception:
                        pass
            chat.delete()
            return {'success': True, 'deleted_completely': True}

        # Иначе — скрываем чат только у этого пользователя
        participant.deleted_at = timezone.now()
        participant.save(update_fields=['deleted_at'])

        # Помечаем все сообщения пользователя как удалённые для всех
        user_messages = chat.messages.filter(
            sender=user, deleted_at__isnull=True
        )
        for msg in user_messages:
            if msg.file:
                try:
                    msg.file.delete(save=False)
                except Exception:
                    pass
        user_messages.update(deleted_at=timezone.now())

        # Если пользователь был админом — передаём права
        if chat.admin_id == user.id:
            next_admin = ChatParticipant.objects.filter(
                chat=chat,
                deleted_at__isnull=True,
            ).exclude(user=user).order_by('joined_at').first()

            if next_admin:
                chat.admin = next_admin.user
                chat.save(update_fields=['admin'])

                # Системное сообщение о смене админа
                sys_msg = Message.objects.create(
                    chat=chat,
                    sender=user,
                    content=f'{user.username} удалил чат. Новый администратор: {next_admin.user.username}',
                    message_type='text',
                    is_delivered=True,
                )
                for p in chat.participants.filter(
                        chatparticipant__deleted_at__isnull=True
                ):
                    MessageStatus.objects.create(
                        message=sys_msg, user=p, is_read=(p.id == user.id)
                    )
            else:
                chat.admin = None
                chat.save(update_fields=['admin'])

        return {'success': True, 'deleted_completely': False}

    @staticmethod
    @transaction.atomic
    def clear_chat_history(chat, user):
        """
        Очистить историю чата у пользователя (не удаляя чат).
        Устанавливает cleared_at = сейчас.
        """
        try:
            participant = ChatParticipant.objects.get(chat=chat, user=user)
        except ChatParticipant.DoesNotExist:
            return {'success': False, 'error': 'Вы не участник этого чата'}

        participant.cleared_at = timezone.now()
        participant.save(update_fields=['cleared_at'])
        return {'success': True}

    @staticmethod
    @transaction.atomic
    def delete_message(message, user):
        """
        Удалить сообщение.
        - Если пользователь автор — soft delete для всех
        - Если не автор — скрыть только у себя
        """
        if message.sender_id == user.id:
            # Автор — удаляем для всех
            message.soft_delete()
            return {'success': True, 'type': 'deleted_for_all'}
        else:
            # Не автор — скрываем только у себя
            message.hide_for_user(user)
            return {'success': True, 'type': 'hidden_for_user'}


class ChatQueryService:
    """Сервис для получения чатов с учётом soft delete"""

    @staticmethod
    def get_user_chats(user):
        """Получить активные чаты пользователя"""
        chat_ids = ChatParticipant.objects.filter(
            user=user, deleted_at__isnull=True
        ).values_list('chat_id', flat=True)

        return Chat.objects.filter(id__in=chat_ids)

    @staticmethod
    def get_chat_messages(chat, user):
        """Получить сообщения чата с учётом soft delete"""
        # Получаем cleared_at пользователя
        try:
            participant = ChatParticipant.objects.get(chat=chat, user=user)
            cleared_at = participant.cleared_at
        except ChatParticipant.DoesNotExist:
            cleared_at = None

        qs = chat.messages.filter(deleted_at__isnull=True).exclude(deleted_by=user)

        if cleared_at:
            qs = qs.filter(created_at__gt=cleared_at)

        return qs.select_related('sender').order_by('created_at')