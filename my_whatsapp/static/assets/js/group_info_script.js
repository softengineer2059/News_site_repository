// CSRF токен
    function getCSRFToken() {
        const tokenInput = document.querySelector('[name=csrfmiddlewaretoken]');
        if (tokenInput) return tokenInput.value;
        const name = 'csrftoken';
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    // Показать уведомление
    function showToast(message, type = 'success') {
        const toast = document.createElement('div');
        toast.className = `toast-message ${type}`;
        toast.textContent = message;
        document.body.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transition = 'opacity 0.3s';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // Изменить название группы
    function editGroupName() {
        const newName = prompt('Введите новое название группы:', '{{ chat.name }}');
        if (newName && newName.trim() !== '') {
            fetch('/group-info/{{ chat.id }}/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/x-www-form-urlencoded',
                    'X-CSRFToken': getCSRFToken(),
                },
                body: new URLSearchParams({
                    'action': 'rename_group',
                    'name': newName.trim()
                })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    showToast('Название группы изменено', 'success');
                    location.reload();
                } else {
                    showToast('Ошибка: ' + data.error, 'error');
                }
            })
            .catch(() => showToast('Ошибка соединения', 'error'));
        }
    }

    // Добавить участника
    function addParticipant() {
        const select = document.getElementById('addParticipantSelect');
        const userId = select.value;
        if (!userId) {
            showToast('Выберите пользователя', 'error');
            return;
        }

        const btn = document.getElementById('addParticipantBtn');
        btn.disabled = true;
        btn.textContent = '⏳ Добавление...';

        fetch('/group-info/{{ chat.id }}/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCSRFToken(),
            },
            body: new URLSearchParams({
                'action': 'add_participant',
                'user_id': userId
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Участник добавлен', 'success');
                location.reload();
            } else {
                showToast('Ошибка: ' + data.error, 'error');
            }
        })
        .catch(() => showToast('Ошибка соединения', 'error'))
        .finally(() => {
            btn.disabled = false;
            btn.textContent = '➕ Добавить';
        });
    }

    // Удалить участника
    function removeParticipant(userId) {
        if (!confirm('Удалить этого участника из группы?')) return;

        fetch('/group-info/{{ chat.id }}/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCSRFToken(),
            },
            body: new URLSearchParams({
                'action': 'remove_participant',
                'user_id': userId
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Участник удален', 'success');
                location.reload();
            } else {
                showToast('Ошибка: ' + data.error, 'error');
            }
        })
        .catch(() => showToast('Ошибка соединения', 'error'));
    }

    // Передать права администратора (выбор пользователя)
    function transferAdminManually() {
        const chatId = document.getElementById('group-info')?.dataset.chatId;
        const userId = prompt('Введите ID пользователя, которому хотите передать права администратора:');
        if (!userId) return;

        fetch('/group-info/{{ chat.id }}/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCSRFToken(),
            },
            body: new URLSearchParams({
                'action': 'transfer_admin',
                'new_admin_id': userId
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Права администратора переданы', 'success');
                location.reload();
            } else {
                showToast('Ошибка: ' + data.error, 'error');
            }
        })
        .catch(() => showToast('Ошибка соединения', 'error'));
    }

    // Передать права администратора (через кнопку рядом с пользователем)
    function transferAdmin(userId) {
        if (!confirm('Назначить этого пользователя администратором?')) return;

        fetch('/group-info/{{ chat.id }}/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCSRFToken(),
            },
            body: new URLSearchParams({
                'action': 'transfer_admin',
                'new_admin_id': userId
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                showToast('Права администратора переданы', 'success');
                location.reload();
            } else {
                showToast('Ошибка: ' + data.error, 'error');
            }
        })
        .catch(() => showToast('Ошибка соединения', 'error'));
    }

    // Покинуть группу
    function leaveGroup() {
        if (!confirm('Вы уверены, что хотите покинуть группу?')) return;

        fetch('/group-info/{{ chat.id }}/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCSRFToken(),
            },
            body: new URLSearchParams({
                'action': 'leave_group'
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                if (data.deleted) {
                    showToast('Группа удалена', 'info');
                } else {
                    showToast('Вы покинули группу', 'success');
                }
                window.location.href = '/';
            } else {
                showToast('Ошибка: ' + data.error, 'error');
            }
        })
        .catch(() => showToast('Ошибка соединения', 'error'));
    }

    // Удалить группу (только для администратора)
    function deleteGroup() {
    // 👇 Получаем chat.id из data-атрибута
    const chatId = document.getElementById('group-info')?.dataset.chatId;

    if (!chatId) {
        showToast('Ошибка: не найден ID чата', 'error');
        return;
    }

    if (!confirm('Вы уверены, что хотите удалить группу? Это действие нельзя отменить!\nВсе сообщения будут удалены безвозвратно.')) return;
    if (!confirm('Вы действительно хотите удалить группу со всей перепиской?')) return;

    fetch(`/delete-group/${chatId}/`, {   // 👈 используем переменную
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
            'X-CSRFToken': getCSRFToken(),
        },
        body: new URLSearchParams({
            'action': 'delete_group'
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showToast('Группа удалена', 'info');
            window.location.href = '/';
        } else {
            showToast('Ошибка: ' + data.error, 'error');
        }
    })
    .catch(() => showToast('Ошибка соединения', 'error'));
}