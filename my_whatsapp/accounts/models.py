from django.db import models
from chats.models import Chat
from django.contrib.auth.models import AbstractUser
from django.utils import timezone


class User(AbstractUser):
    phone = models.CharField(max_length=15, unique=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    last_seen = models.DateTimeField(default=timezone.now)
    is_online = models.BooleanField(default=False)

    # Для аналога WhatsApp - контакты (many-to-many через себя)
    contacts = models.ManyToManyField('self', symmetrical=False, blank=True)

    # Исправляем конфликт с auth.User
    groups = models.ManyToManyField(
        'auth.Group',
        related_name='custom_user_set',  # Уникальное имя для обратной связи
        blank=True,
        verbose_name='groups',
        help_text='The groups this user belongs to.'
    )

    user_permissions = models.ManyToManyField(
        'auth.Permission',
        related_name='custom_user_set',  # Уникальное имя для обратной связи
        blank=True,
        verbose_name='user permissions',
        help_text='Specific permissions for this user.'
    )

    def __str__(self):
        return f"{self.username} ({self.phone})"

    def update_last_seen(self):
        self.last_seen = timezone.now()
        self.save(update_fields=['last_seen'])

    def get_contacts_count(self):
        """Количество контактов пользователя"""
        return self.contacts.count()

    def get_online_contacts(self):
        """Получить контакты, которые онлайн"""
        return self.contacts.filter(is_online=True)

    def get_unread_messages_count(self):
        """Общее количество непрочитанных сообщений"""
        chats = self.chats.all()
        total_unread = 0
        for chat in chats:
            total_unread += chat.get_unread_count(self)
        return total_unread

    def get_recent_chats(self, limit=10):
        """Последние чаты пользователя"""
        return self.chats.all().order_by('-updated_at')[:limit]

    def add_contact(self, user):
        """Добавить контакт"""
        if user != self and user not in self.contacts.all():
            self.contacts.add(user)
            return True
        return False

    def remove_contact(self, user):
        """Удалить контакт"""
        self.contacts.remove(user)


class UserStatus(models.Model):
    """Статус пользователя (как в WhatsApp)"""
    STATUS_TYPES = [
        ('text', 'Text'),
        ('image', 'Image'),
        ('video', 'Video'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='statuses')
    content = models.TextField()
    media = models.FileField(upload_to='statuses/', null=True, blank=True)
    status_type = models.CharField(max_length=10, choices=STATUS_TYPES, default='text')
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.expires_at:
            # Статус живет 24 часа
            self.expires_at = timezone.now() + timezone.timedelta(hours=24)
        super().save(*args, **kwargs)