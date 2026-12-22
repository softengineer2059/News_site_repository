from django.db import models
from django.conf import settings
from django.utils import timezone


class Chat(models.Model):
    CHAT_TYPES = [
        ('private', 'Private Chat'),
        ('group', 'Group Chat'),
    ]

    chat_type = models.CharField(max_length=10, choices=CHAT_TYPES, default='private')
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='chats',
        through='ChatParticipant'  # 👈 явная through-модель
    )
    name = models.CharField(max_length=100, blank=True)
    avatar = models.ImageField(upload_to='chat_avatars/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='admin_groups'
    )

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        if self.chat_type == 'private':
            return f"Private chat {self.id}"
        return self.name or f"Group chat {self.id}"

    def get_last_message(self, for_user=None):
        """Последнее сообщение с учётом удалений для пользователя"""
        qs = self.messages.filter(deleted_at__isnull=True)
        if for_user:
            qs = qs.exclude(deleted_by=for_user)
            # Учитываем cleared_at
            try:
                participant = ChatParticipant.objects.get(chat=self, user=for_user)
                if participant.cleared_at:
                    qs = qs.filter(created_at__gt=participant.cleared_at)
            except ChatParticipant.DoesNotExist:
                pass
        return qs.first()

    def get_unread_count(self, user):
        return self.messages.filter(
            is_read=False,
            deleted_at__isnull=True,
        ).exclude(
            sender=user
        ).exclude(
            deleted_by=user
        ).count()


class Message(models.Model):
    MESSAGE_TYPES = [
        ('text', 'Text'),
        ('image', 'Image'),
        ('video', 'Video'),
        ('audio', 'Audio'),
        ('document', 'Document'),
        ('location', 'Location'),
        ('contact', 'Contact'),
    ]

    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_messages'
    )
    message_type = models.CharField(max_length=10, choices=MESSAGE_TYPES, default='text')
    content = models.TextField()
    file = models.FileField(upload_to='chat_files/%Y/%m/%d/', null=True, blank=True)
    is_read = models.BooleanField(default=False)
    is_delivered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reply_to = models.ForeignKey(
        'self', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='replies'
    )

    # 👇 Soft delete
    deleted_at = models.DateTimeField(null=True, blank=True)  # удалено для всех
    deleted_by = models.ManyToManyField(  # скрыто только для этих пользователей
        settings.AUTH_USER_MODEL,
        related_name='hidden_messages',
        blank=True,
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.sender.username}: {self.content[:50]}"

    def soft_delete(self):
        """Удалить сообщение для всех"""
        self.deleted_at = timezone.now()
        # Удаляем физический файл (по желанию)
        if self.file:
            try:
                self.file.delete(save=False)
            except Exception:
                pass
        self.save(update_fields=['deleted_at'])

    def hide_for_user(self, user):
        """Скрыть сообщение для конкретного пользователя"""
        self.deleted_by.add(user)


class MessageStatus(models.Model):
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name='statuses')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ['message', 'user']


class ChatParticipant(models.Model):
    chat = models.ForeignKey(Chat, on_delete=models.CASCADE, related_name='participant_info')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    nickname = models.CharField(max_length=50, blank=True)
    muted_until = models.DateTimeField(null=True, blank=True)
    pinned = models.BooleanField(default=False)
    joined_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    # 👇 Soft delete для чата у пользователя
    deleted_at = models.DateTimeField(null=True, blank=True)   # чат удалён у пользователя
    cleared_at = models.DateTimeField(null=True, blank=True)   # история очищена до момента

    class Meta:
        unique_together = ['chat', 'user']

    def __str__(self):
        return f"{self.user.username} in {self.chat.id}"