from .models import User


def users_context(request):
    if request.user.is_authenticated:
        # Получаем всех пользователей для списка контактов
        users = User.objects.exclude(id=request.user.id)
        return {
            'all_users': users,
        }
    return {}