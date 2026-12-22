import os
from django.core.files.storage import default_storage


class AvatarManager:
    """Класс для управления аватарами пользователей"""

    @staticmethod
    def delete_avatar_file(user):
        """Удалить файл аватара"""
        if user.avatar:
            # Проверяем существование файла
            if default_storage.exists(user.avatar.name):
                default_storage.delete(user.avatar.name)
            user.avatar = None
            user.save(update_fields=['avatar'])

    @staticmethod
    def replace_avatar(user, new_avatar):
        """Заменить аватар с удалением старого"""
        # Сохраняем старый путь
        old_avatar_path = user.avatar.path if user.avatar else None

        # Обновляем аватар
        user.avatar = new_avatar
        user.save(update_fields=['avatar'])

        # Удаляем старый файл если он существует
        if old_avatar_path and os.path.isfile(old_avatar_path):
            os.remove(old_avatar_path)

    @staticmethod
    def get_avatar_url(user):
        """Получить URL аватара или дефолтный"""
        if user.avatar and user.avatar.url:
            return user.avatar.url
        return '/static/default_avatar.png'