from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from .models import User, UserStatus


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """
    Админка для кастомной модели пользователя.
    Наследуемся от UserAdmin, чтобы сохранить всю стандартную функциональность.
    """

    # Поля, отображаемые в списке пользователей
    list_display = [
        'username',
        'phone',
        'email',
        'first_name',
        'last_name',
        'last_seen',
        'is_active',
        'is_staff'
    ] # 'avatar_preview', 'is_online_badge',

    # Поля-ссылки (при клике открывается редактирование)
    list_display_links = ['username', 'phone']

    # Поля для поиска
    search_fields = ['username', 'phone', 'email', 'first_name', 'last_name']

    # Фильтры справа
    list_filter = [
        'is_online',
        'is_active',
        'is_staff',
        'is_superuser',
        'date_joined'
    ]

    # Поля, которые можно редактировать прямо в списке
    list_editable = ['is_active', 'is_staff']

    # Количество записей на странице
    list_per_page = 25

    # Поля только для чтения
    readonly_fields = ['last_login', 'date_joined', 'avatar_preview']

    # Группировка полей в форме редактирования
    fieldsets = (
        # Стандартные секции UserAdmin
        (None, {
            'fields': ('username', 'password')
        }),
        ('Personal info', {
            'fields': ('first_name', 'last_name', 'email', 'phone', 'bio')
        }),
        ('WhatsApp Info', {
            'fields': ('avatar', 'avatar_preview', 'is_online', 'last_seen', 'contacts'),
            'classes': ('wide',),  # Широкая секция
            'description': 'Информация для мессенджера'
        }),
        ('Permissions', {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        ('Important dates', {
            'fields': ('last_login', 'date_joined'),
            'classes': ('collapse',)  # Секция свернута по умолчанию
        }),
    )

    # Поля при создании нового пользователя
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'phone', 'password1', 'password2'),
        }),
        ('Personal info', {
            'fields': ('first_name', 'last_name', 'email', 'bio')
        }),
        ('WhatsApp Info', {
            'fields': ('avatar', 'is_online')
        }),
    )

    # Настройка отображения ManyToMany полей
    filter_horizontal = ['groups', 'user_permissions', 'contacts']

    # Кастомный метод для отображения аватара
    def avatar_preview(self, obj):
        #Отображение миниатюры аватара в админке
        if obj.avatar:
            return format_html(
                '<img src="{}" style="width: 50px; height: 50px; border-radius: 50%; object-fit: cover;" />',
                obj.avatar.url
            )
        """return format_html(
            '<div style="width: 50px; height: 50px; border-radius: 50%; background: #ccc; display: flex; align-items: center; justify-content: center; font-size: 24px;">👤</div>'
        )"""

    avatar_preview.short_description = 'Аватар' 

    # Кастомный метод для статуса онлайн
    def is_online_badge(self, obj):
        #Отображение статуса онлайн в виде бейджа
        if obj.is_online:
            return format_html(
                '<span style="color: green; font-weight: bold;">🟢 Онлайн</span>'
            )
        return format_html(
            '<span style="color: gray;">⚫ Офлайн</span>'
        )

    is_online_badge.short_description = 'Статус'

    # Действия (actions) для массовых операций
    actions = ['make_online', 'make_offline', 'activate_users', 'deactivate_users']

    def make_online(self, request, queryset):
        """Перевести выбранных пользователей в онлайн"""
        updated = queryset.update(is_online=True)
        self.message_user(request, f'{updated} пользователей переведены в онлайн.')

    make_online.short_description = "Перевести в онлайн"

    def make_offline(self, request, queryset):
        """Перевести выбранных пользователей в офлайн"""
        updated = queryset.update(is_online=False)
        self.message_user(request, f'{updated} пользователей переведены в офлайн.')

    make_offline.short_description = "Перевести в офлайн"

    def activate_users(self, request, queryset):
        """Активировать выбранных пользователей"""
        updated = queryset.update(is_active=True)
        self.message_user(request, f'{updated} пользователей активированы.')

    activate_users.short_description = "Активировать пользователей"

    def deactivate_users(self, request, queryset):
        """Деактивировать выбранных пользователей"""
        updated = queryset.update(is_active=False)
        self.message_user(request, f'{updated} пользователей деактивированы.')

    deactivate_users.short_description = "Деактивировать пользователей"

    # Сохраняем last_seen при сохранении
    def save_model(self, request, obj, form, change):
        """Обновляем last_seen при сохранении"""
        if change:  # Если редактируем существующего пользователя
            obj.update_last_seen()
        super().save_model(request, obj, form, change)


@admin.register(UserStatus)
class UserStatusAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status_type', 'created_at', 'expires_at'] #'status_preview',
    list_display_links = ['id', 'user']
    list_filter = ['status_type', 'created_at']
    search_fields = ['user__username', 'user__phone', 'content']
    readonly_fields = ['created_at', 'expires_at']

    fieldsets = (
        (None, {
            'fields': ('user', 'content', 'media', 'status_type')
        }),
        ('Временные метки', {
            'fields': ('created_at', 'expires_at'),
            'classes': ('collapse',)
        }),
    )

    raw_id_fields = ['user']

    """def status_preview(self, obj):
        #Превью статуса
        if obj.media:
            return format_html('📎 Медиафайл')
        return obj.content[:50] + ('...' if len(obj.content) > 50 else '')

    status_preview.short_description = 'Статус'"""