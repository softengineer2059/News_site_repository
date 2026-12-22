from django.contrib import admin
from django.utils.html import format_html
from .models import *


class ChatParticipantInline(admin.TabularInline):
    """Inline для управления участниками чата через through-модель"""
    model = ChatParticipant
    extra = 0
    fields = ['user', 'nickname', 'is_active', 'pinned', 'deleted_at', 'cleared_at']
    raw_id_fields = ['user']
    readonly_fields = ['joined_at']
    verbose_name = "Участник"
    verbose_name_plural = "Участники"


@admin.register(Chat)
class ChatAdmin(admin.ModelAdmin):
    list_display = ['id', 'chat_type', 'display_name', 'participants_count',
                    'last_message_preview', 'created_at', 'updated_at']
    list_display_links = ['id', 'display_name']
    list_filter = ['chat_type', 'created_at', 'updated_at']
    search_fields = ['id', 'name', 'participants__username', 'participants__phone']
    readonly_fields = ['created_at', 'updated_at', 'participants_count']

    fieldsets = (
        ('Основная информация', {
            'fields': ('chat_type', 'name', 'avatar', 'admin')
        }),
        ('Системная информация', {
            'fields': ('created_at', 'updated_at', 'participants_count'),
            'classes': ('collapse',)
        }),
    )

    inlines = [ChatParticipantInline]  # 👈 участники управляются через inline

    def display_name(self, obj):
        if obj.chat_type == 'private':
            participants = obj.participants.all()[:2]
            names = ', '.join([p.username for p in participants])
            return format_html('<strong>💬 {}</strong>', names)
        else:
            return format_html('<strong>👥 {}</strong>', obj.name or f"Group {obj.id}")

    display_name.short_description = 'Чат'

    def participants_count(self, obj):
        count = obj.participants.count()
        return format_html('<span style="color: green;">{}</span>', count)

    participants_count.short_description = 'Участников'

    def last_message_preview(self, obj):
        last_msg = obj.get_last_message()
        if last_msg:
            return format_html(
                '<span style="color: gray;">{}: {}</span>',
                last_msg.sender.username,
                last_msg.content[:50]
            )
        return "Нет сообщений"

    last_message_preview.short_description = 'Последнее сообщение'


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['id', 'chat_preview', 'sender_info', 'message_type_badge',
                    'content_preview', 'is_delivered',
        'created_at', 'is_read', 'deleted_at'] #'is_deleted', 'is_read_badge',
    list_display_links = ['id', 'content_preview']
    list_filter = ['message_type', 'is_read', 'is_delivered',
                   'deleted_at', 'created_at']
    search_fields = ['content', 'sender__username', 'sender__phone', 'chat__id']
    readonly_fields = ['created_at', 'updated_at', 'deleted_by']

    fieldsets = (
        ('Информация о сообщении', {
            'fields': ('chat', 'sender', 'message_type')
        }),
        ('Содержание', {
            'fields': ('content', 'file', 'reply_to')
        }),
        ('Статусы', {
            'fields': ('is_delivered', 'is_read')
        }),
        ('Удаление', {
            'fields': ('deleted_at', 'deleted_by'),
            'classes': ('collapse',)
        }),
        ('Временные метки', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    raw_id_fields = ['chat', 'sender', 'reply_to']

    @admin.display(description='Чат')
    def chat_preview(self, obj):
        if obj.chat.chat_type == 'private':
            participants = obj.chat.participants.all()[:2]
            names = ', '.join([p.username for p in participants])
            return f"💬 {names}"
        return f"👥 {obj.chat.name or obj.chat.id}"

    chat_preview.short_description = 'Чат'

    def sender_info(self, obj):
        return format_html('<b>{}</b><br><small>{}</small>',
                           obj.sender.username, obj.sender.phone)

    sender_info.short_description = 'Отправитель'

    def message_type_badge(self, obj):
        colors = {
            'text': 'green', 'image': 'blue', 'video': 'purple',
            'audio': 'orange', 'document': 'red', 'location': 'brown',
            'contact': 'pink',
        }
        color = colors.get(obj.message_type, 'gray')
        return format_html('<span style="color: {}; font-weight: bold;">📎 {}</span>',
                           color, obj.get_message_type_display())

    message_type_badge.short_description = 'Тип'

    def content_preview(self, obj):
        if obj.file:
            return format_html('📁 <a href="{}" target="_blank">Файл</a>', obj.file.url)
        return obj.content[:100] + ('...' if len(obj.content) > 100 else '')

    content_preview.short_description = 'Содержание'

    """def is_read_badge(self, obj):
        if obj.is_read:
            return format_html('<span style="color: green;">✓✓ Прочитано</span>')
        return format_html('<span style="color: gray;">✓ Отправлено</span>')

    is_read_badge.short_description = 'Статус'

    def is_deleted(self, obj):
        if obj.deleted_at:
            return format_html('<span style="color: red;">🗑️ Удалено</span>')
        return format_html('<span style="color: green;">Активно</span>')

    is_deleted.short_description = 'Удалено'"""

    actions = ['mark_as_read', 'mark_as_unread', 'soft_delete_messages']

    def mark_as_read(self, request, queryset):
        updated = queryset.update(is_read=True)
        self.message_user(request, f'{updated} сообщений отмечено как прочитанные.')

    mark_as_read.short_description = "Отметить как прочитанные"

    def mark_as_unread(self, request, queryset):
        updated = queryset.update(is_read=False)
        self.message_user(request, f'{updated} сообщений отмечено как непрочитанные.')

    mark_as_unread.short_description = "Отметить как непрочитанные"

    def soft_delete_messages(self, request, queryset):
        from django.utils import timezone
        updated = queryset.update(deleted_at=timezone.now())
        self.message_user(request, f'{updated} сообщений помечено как удалённые.')

    soft_delete_messages.short_description = "Мягко удалить сообщения"


@admin.register(MessageStatus)
class MessageStatusAdmin(admin.ModelAdmin):
    list_display = ['id', 'message_preview', 'user_info', 'read_at']# 'is_read_badge'
    list_display_links = ['id', 'message_preview']
    list_filter = ['is_read', 'read_at']
    search_fields = ['message__content', 'user__username', 'user__phone']
    readonly_fields = ['read_at']

    fieldsets = (
        ('Статус сообщения', {
            'fields': ('message', 'user', 'is_read', 'read_at')
        }),
    )

    raw_id_fields = ['message', 'user']

    def message_preview(self, obj):
        return f"Message #{obj.message.id}: {obj.message.content[:50]}"

    message_preview.short_description = 'Сообщение'

    def user_info(self, obj):
        return format_html('{}<br><small>{}</small>', obj.user.username, obj.user.phone)

    user_info.short_description = 'Пользователь'

    def is_read_badge(self, obj):
        if obj.is_read:
            return format_html('<span style="color: green;">✓ Прочитано</span>')
        return format_html('<span style="color: red;">✗ Не прочитано</span>')

    is_read_badge.short_description = 'Статус'


@admin.register(ChatParticipant)
class ChatParticipantAdmin(admin.ModelAdmin):
    list_display = ['id', 'chat_display', 'user_info', 'nickname', 'pinned_badge',
                    'muted_status', 'joined_at'] #'deleted_status'
    list_display_links = ['id', 'chat_display']
    list_filter = ['pinned', 'is_active', 'deleted_at', 'joined_at']
    search_fields = ['chat__name', 'chat__id', 'user__username', 'user__phone', 'nickname']
    readonly_fields = ['joined_at']

    fieldsets = (
        ('Участник чата', {
            'fields': ('chat', 'user', 'nickname', 'is_active')
        }),
        ('Настройки', {
            'fields': ('pinned', 'muted_until')
        }),
        ('Soft Delete', {
            'fields': ('deleted_at', 'cleared_at'),
            'classes': ('collapse',)
        }),
        ('Системная информация', {
            'fields': ('joined_at',),
            'classes': ('collapse',)
        }),
    )

    raw_id_fields = ['chat', 'user']

    def chat_display(self, obj):
        if obj.chat.chat_type == 'private':
            return f"💬 Чат #{obj.chat.id}"
        return f"👥 {obj.chat.name or f'Группа #{obj.chat.id}'}"

    chat_display.short_description = 'Чат'

    def user_info(self, obj):
        if obj.nickname:
            return format_html('<b>{}</b> (<i>{}</i>)<br><small>{}</small>',
                               obj.nickname, obj.user.username, obj.user.phone)
        return format_html('<b>{}</b><br><small>{}</small>',
                           obj.user.username, obj.user.phone)

    user_info.short_description = 'Пользователь'

    def pinned_badge(self, obj):
        if obj.pinned:
            return format_html('<span style="color: green;">📌 Закреплен</span>')
        return "—"

    pinned_badge.short_description = 'Закреплен'

    def muted_status(self, obj):
        from django.utils import timezone
        if obj.muted_until and obj.muted_until > timezone.now():
            return format_html('<span style="color: orange;">🔇 До {}</span>',
                               obj.muted_until.strftime('%d.%m.%Y %H:%M'))
        return "🔊 Включен"

    muted_status.short_description = 'Уведомления'

    """def deleted_status(self, obj):
        if obj.deleted_at:
            return format_html('<span style="color: red;">🗑️ Удалён {}</span>',
                               obj.deleted_at.strftime('%d.%m.%Y'))
        return format_html('<span style="color: green;">Активен</span>')"""

    #deleted_status.short_description = 'Чат у пользователя'

    actions = ['pin_chats', 'unpin_chats', 'mute_for_day', 'restore_chats']

    def pin_chats(self, request, queryset):
        updated = queryset.update(pinned=True)
        self.message_user(request, f'{updated} чатов закреплено.')

    pin_chats.short_description = "Закрепить выбранные чаты"

    def unpin_chats(self, request, queryset):
        updated = queryset.update(pinned=False)
        self.message_user(request, f'{updated} чатов откреплено.')

    unpin_chats.short_description = "Открепить выбранные чаты"

    def mute_for_day(self, request, queryset):
        from django.utils import timezone
        mute_until = timezone.now() + timezone.timedelta(days=1)
        updated = queryset.update(muted_until=mute_until)
        self.message_user(request, f'Уведомления отключены на день для {updated} чатов.')

    mute_for_day.short_description = "Отключить уведомления на день"

    def restore_chats(self, request, queryset):
        """Восстановить удалённые чаты"""
        updated = queryset.update(deleted_at=None, cleared_at=None)
        self.message_user(request, f'{updated} чатов восстановлено.')

    restore_chats.short_description = "Восстановить удалённые чаты"