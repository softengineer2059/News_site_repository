(function() {
    'use strict';

    const CSRF = document.querySelector('[name=csrfmiddlewaretoken]')?.value
                 || document.getElementById('csrf_token')?.value
                 || getCookie('csrftoken');

    function getCookie(name) {
        let value = null;
        if (document.cookie) {
            for (const cookie of document.cookie.split(';')) {
                const c = cookie.trim();
                if (c.startsWith(name + '=')) {
                    value = decodeURIComponent(c.substring(name.length + 1));
                    break;
                }
            }
        }
        return value;
    }

    // ========== КОНТЕКСТНОЕ МЕНЮ ==========
    let contextMenu = null;

    function createContextMenu(items) {
        closeContextMenu();

        const menu = document.createElement('div');
        menu.className = 'custom-context-menu';
        menu.style.cssText = `
            position: fixed;
            background: #fff;
            border-radius: 8px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.2);
            padding: 6px 0;
            z-index: 10000;
            min-width: 200px;
            animation: ctxFadeIn 0.15s ease;
        `;

        items.forEach(item => {
            const el = document.createElement('div');
            el.className = 'ctx-item';
            el.style.cssText = `
                padding: 10px 16px;
                cursor: pointer;
                display: flex;
                align-items: center;
                gap: 10px;
                font-size: 14px;
                color: ${item.danger ? '#dc3545' : '#212529'};
                transition: background 0.15s;
            `;
            el.innerHTML = `<span style="font-size:16px;">${item.icon || ''}</span> ${item.label}`;

            el.addEventListener('mouseenter', () => {
                el.style.background = item.danger ? '#f8d7da' : '#f1f3f4';
            });
            el.addEventListener('mouseleave', () => {
                el.style.background = 'transparent';
            });
            el.addEventListener('click', (e) => {
                e.stopPropagation();
                closeContextMenu();
                item.action();
            });

            menu.appendChild(el);
        });

        document.body.appendChild(menu);
        contextMenu = menu;
        return menu;
    }

    function closeContextMenu() {
        if (contextMenu) {
            contextMenu.remove();
            contextMenu = null;
        }
    }

    function positionMenu(menu, x, y) {
        const rect = menu.getBoundingClientRect();
        const winW = window.innerWidth;
        const winH = window.innerHeight;

        if (x + rect.width > winW) x = winW - rect.width - 10;
        if (y + rect.height > winH) y = winH - rect.height - 10;

        menu.style.left = x + 'px';
        menu.style.top = y + 'px';
    }

    // ========== КОНТЕКСТНОЕ МЕНЮ ДЛЯ ЧАТОВ ==========
    document.addEventListener('contextmenu', function(e) {
        const chatItem = e.target.closest('.chat-list-item');
        const messageItem = e.target.closest('.message-feed');

        if (chatItem) {
            e.preventDefault();
            handleChatContextMenu(chatItem, e.clientX, e.clientY);
        } else if (messageItem) {
            e.preventDefault();
            handleMessageContextMenu(messageItem, e.clientX, e.clientY);
        } else {
            closeContextMenu();
        }
    });

    function handleChatContextMenu(chatItem, x, y) {
        const href = chatItem.getAttribute('href') || '';
        const match = href.match(/chat_id=(\d+)/);
        if (!match) return;

        const chatId = match[1];
        const chatName = chatItem.querySelector('.list-group-item-heading span')?.textContent?.trim() || 'чат';

        const menu = createContextMenu([
            {
                icon: '🗑️',
                label: 'Удалить чат',
                danger: true,
                action: () => confirmDeleteChat(chatId, chatName)
            },
            {
                icon: '🧹',
                label: 'Очистить историю',
                danger: false,
                action: () => confirmClearChat(chatId, chatName)
            }
        ]);

        positionMenu(menu, x, y);
    }

    function confirmDeleteChat(chatId, chatName) {
        if (!confirm(`Удалить чат "${chatName}"?\n\nВаши сообщения будут удалены у всех участников.`)) {
            return;
        }

        fetch(`/chat/${chatId}/delete/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': CSRF,
                'X-Requested-With': 'XMLHttpRequest',
            },
            credentials: 'same-origin',
        })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showToast('Чат удалён', 'success');
                setTimeout(() => {
                    if (data.deleted_completely) {
                        window.location.href = '/';
                    } else {
                        window.location.reload();
                    }
                }, 600);
            } else {
                showToast(data.error || 'Ошибка удаления', 'error');
            }
        })
        .catch(err => {
            console.error(err);
            showToast('Ошибка соединения', 'error');
        });
    }

    function confirmClearChat(chatId, chatName) {
        if (!confirm(`Очистить историю чата "${chatName}"?\n\nИстория будет скрыта только у вас.`)) {
            return;
        }

        fetch(`/chat/${chatId}/clear/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': CSRF,
                'X-Requested-With': 'XMLHttpRequest',
            },
            credentials: 'same-origin',
        })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showToast('История очищена', 'success');
                setTimeout(() => window.location.reload(), 600);
            } else {
                showToast(data.error || 'Ошибка', 'error');
            }
        });
    }

    // ========== КОНТЕКСТНОЕ МЕНЮ ДЛЯ СООБЩЕНИЙ ==========
    function handleMessageContextMenu(messageItem, x, y) {
        const messageId = messageItem.dataset.messageId;
        if (!messageId) return;

        const isOwner = messageItem.classList.contains('own-message');

        const items = [];

        if (isOwner) {
            items.push({
                icon: '🗑️',
                label: 'Удалить сообщение',
                danger: true,
                action: () => confirmDeleteMessage(messageId, true)
            });
        } else {
            items.push({
                icon: '🙈',
                label: 'Скрыть у себя',
                danger: false,
                action: () => confirmDeleteMessage(messageId, false)
            });
        }

        // Копировать текст
        const content = messageItem.querySelector('.mf-content')?.textContent?.trim();
        if (content) {
            items.push({
                icon: '📋',
                label: 'Копировать текст',
                danger: false,
                action: () => {
                    navigator.clipboard.writeText(content).then(() => {
                        showToast('Скопировано', 'success');
                    });
                }
            });
        }

        const menu = createContextMenu(items);
        positionMenu(menu, x, y);
    }

    function confirmDeleteMessage(messageId, isOwner) {
        const msg = isOwner
            ? 'Удалить сообщение для всех?'
            : 'Скрыть сообщение у себя?';

        if (!confirm(msg)) return;

        fetch(`/message/${messageId}/delete/`, {
            method: 'POST',
            headers: {
                'X-CSRFToken': CSRF,
                'X-Requested-With': 'XMLHttpRequest',
            },
            credentials: 'same-origin',
        })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                showToast(
                    data.type === 'deleted_for_all'
                        ? 'Сообщение удалено'
                        : 'Сообщение скрыто',
                    'success'
                );
                setTimeout(() => window.location.reload(), 500);
            } else {
                showToast(data.error || 'Ошибка', 'error');
            }
        });
    }

    // ========== TOAST ==========
    function showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.style.cssText = `
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: ${type === 'success' ? '#28a745' : type === 'error' ? '#dc3545' : '#007bff'};
            color: #fff;
            padding: 12px 20px;
            border-radius: 8px;
            font-size: 14px;
            z-index: 11000;
            box-shadow: 0 4px 12px rgba(0,0,0,0.2);
            animation: slideIn 0.3s ease;
        `;
        toast.textContent = message;
        document.body.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transition = 'opacity 0.3s';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    // Закрытие меню
    document.addEventListener('click', closeContextMenu);
    document.addEventListener('scroll', closeContextMenu, true);
    window.addEventListener('resize', closeContextMenu);
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') closeContextMenu();
    });

    // Стили для анимации
    const style = document.createElement('style');
    style.textContent = `
        @keyframes ctxFadeIn {
            from { opacity: 0; transform: scale(0.95); }
            to { opacity: 1; transform: scale(1); }
        }
        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }
        .chat-list-item, .message-feed { user-select: none; }
        .custom-context-menu { user-select: none; }
    `;
    document.head.appendChild(style);
})();