// chat_full.js - обновленная версия
document.addEventListener('DOMContentLoaded', function() {
    // ===== ИНИЦИАЛИЗАЦИЯ =====
    const chatId = document.getElementById('chat-id')?.value;
    const messageInput = document.getElementById('message-input');
    const sendButton = document.getElementById('send-button');
    const chatBody = document.getElementById('ChatBody');
    const attachButton = document.getElementById('attach-button');
    const fileInput = document.getElementById('file-input');
    const filePreviewContainer = document.getElementById('file-preview-container');

    let selectedFiles = [];
    const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB
    const MAX_FILES_COUNT = 10; // Максимум 10 файлов за раз
    const ALLOWED_TYPES = ['image/*', '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.txt', '.csv'];

    // ===== CSRF ТОКЕН =====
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

    // ===== РАБОТА С ФАЙЛАМИ =====
    if (attachButton) {
        attachButton.addEventListener('click', function(e) {
            e.preventDefault();
            fileInput.click();
        });
    }

    if (fileInput) {
        fileInput.addEventListener('change', function() {
            const files = Array.from(this.files);
            processFiles(files);
            this.value = '';
        });
    }

    function processFiles(files) {
        let validFiles = [];
        let errors = [];

        // Проверка на максимальное количество файлов
        if (selectedFiles.length + files.length > MAX_FILES_COUNT) {
            alert(`Максимум ${MAX_FILES_COUNT} файлов за раз. Вы уже выбрали ${selectedFiles.length} файлов.`);
            return;
        }

        files.forEach(file => {
            // Проверка размера
            if (file.size > MAX_FILE_SIZE) {
                errors.push(`${file.name} (превышает 10MB)`);
                return;
            }

            // Проверка типа
            const isValid = ALLOWED_TYPES.some(type => {
                if (type.endsWith('/*')) {
                    return file.type.startsWith(type.replace('/*', '/'));
                }
                return file.name.endsWith(type);
            });

            if (!isValid) {
                errors.push(`${file.name} (неподдерживаемый формат)`);
                return;
            }

            validFiles.push(file);
        });

        if (errors.length > 0) {
            alert('Некоторые файлы не были добавлены:\n' + errors.join('\n'));
        }

        if (validFiles.length > 0) {
            selectedFiles = [...selectedFiles, ...validFiles];
            updateFilePreview();
        }
    }

    function updateFilePreview() {
        if (!filePreviewContainer) return;

        filePreviewContainer.innerHTML = '';
        filePreviewContainer.style.display = selectedFiles.length > 0 ? 'flex' : 'none';
        filePreviewContainer.style.flexWrap = 'wrap';
        filePreviewContainer.style.gap = '8px';
        filePreviewContainer.style.padding = '5px 10px';
        filePreviewContainer.classList.toggle('active', selectedFiles.length > 0);

        selectedFiles.forEach((file, index) => {
            const item = document.createElement('div');
            item.className = 'file-preview-item';
            item.style.cssText = `
                display: inline-flex !important;
                align-items: center !important;
                gap: 8px !important;
                background: #ffffff !important;
                padding: 5px 10px !important;
                border-radius: 8px !important;
                font-size: 12px !important;
                box-shadow: 0 1px 3px rgba(0,0,0,0.1) !important;
                border: 1px solid #e9ecef !important;
                position: relative !important;
            `;

            const isImage = file.type.startsWith('image/');

            // Создаем превью для изображений
            if (isImage) {
                const reader = new FileReader();
                reader.onload = function(e) {
                    const img = document.createElement('img');
                    img.src = e.target.result;
                    img.alt = file.name;
                    img.style.cssText = `
                        max-width: 50px !important;
                        max-height: 50px !important;
                        border-radius: 4px !important;
                        object-fit: cover !important;
                    `;
                    item.insertBefore(img, item.firstChild);
                };
                reader.readAsDataURL(file);
            }

            const iconSpan = document.createElement('span');
            iconSpan.textContent = getFileIcon(file.name);
            iconSpan.style.fontSize = '20px';

            const infoSpan = document.createElement('span');
            infoSpan.textContent = `${file.name} (${(file.size / 1024).toFixed(1)}KB)`;
            infoSpan.style.cssText = `
                overflow: hidden !important;
                text-overflow: ellipsis !important;
                white-space: nowrap !important;
                max-width: 120px;
            `;

            const removeBtn = document.createElement('span');
            removeBtn.textContent = '×';
            removeBtn.style.cssText = `
                cursor: pointer !important;
                color: #dc3545 !important;
                font-weight: bold !important;
                padding: 0 5px !important;
                font-size: 18px !important;
            `;
            removeBtn.addEventListener('click', function(e) {
                e.stopPropagation();
                selectedFiles.splice(index, 1);
                updateFilePreview();
                updateSendButton();
            });

            // Добавляем элементы в правильном порядке
            if (isImage) {
                // Изображение добавляется через FileReader
                item.appendChild(iconSpan);
                item.appendChild(infoSpan);
                item.appendChild(removeBtn);
            } else {
                item.appendChild(iconSpan);
                item.appendChild(infoSpan);
                item.appendChild(removeBtn);
            }

            filePreviewContainer.appendChild(item);
        });

        updateSendButton();
    }

    function getFileIcon(filename) {
        const ext = filename.split('.').pop().toLowerCase();
        const icons = {
            'pdf': '📄', 'doc': '📝', 'docx': '📝',
            'xls': '📊', 'xlsx': '📊',
            'txt': '📃', 'csv': '📊',
            'ppt': '📽️', 'pptx': '📽️',
            'zip': '📦', 'rar': '📦', '7z': '📦',
            'jpg': '🖼️', 'jpeg': '🖼️', 'png': '🖼️', 'gif': '🖼️'
        };
        return icons[ext] || '📎';
    }

    function formatFileSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / 1024 / 1024).toFixed(1) + ' MB';
    }

    function escapeHtml(unsafe) {
        if (!unsafe) return '';
        const div = document.createElement('div');
        div.textContent = unsafe;
        return div.innerHTML;
    }

    // ===== ОТПРАВКА СООБЩЕНИЙ =====
    function updateSendButton() {
        if (!sendButton) return;
        const hasContent = messageInput.value.trim().length > 0;
        const hasFiles = selectedFiles.length > 0;

        if (hasContent || hasFiles) {
            sendButton.style.opacity = '1';
            sendButton.style.pointerEvents = 'auto';
            sendButton.style.cursor = 'pointer';
        } else {
            sendButton.style.opacity = '0.5';
            sendButton.style.pointerEvents = 'none';
            sendButton.style.cursor = 'default';
        }
    }

    if (messageInput) {
        messageInput.addEventListener('input', updateSendButton);
    }

    async function sendMessage() {
        const content = messageInput.value.trim();
        const hasContent = content.length > 0;
        const hasFiles = selectedFiles.length > 0;

        if ((!hasContent && !hasFiles) || !chatId) {
            console.warn('Нет контента или chatId');
            return;
        }

        const csrfToken = getCSRFToken();
        if (!csrfToken) {
            alert('Ошибка безопасности. Обновите страницу.');
            return;
        }

        // Блокируем кнопку
        const originalHTML = sendButton.innerHTML;
        sendButton.innerHTML = '⏳';
        sendButton.style.opacity = '0.5';
        sendButton.style.pointerEvents = 'none';

        try {
            const formData = new FormData();
            formData.append('chat_id', chatId);
            formData.append('content', content); // Отправляем текст только один раз
            formData.append('message_type', 'text');

            // Добавляем ВСЕ файлы с одинаковым ключом 'file'
            selectedFiles.forEach(file => {
                formData.append('file', file);
            });

            console.log(`Отправка: текст "${content}", файлов: ${selectedFiles.length}`);

            const response = await fetch('/send-message/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken,
                },
                credentials: 'same-origin',
                body: formData
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || `HTTP ${response.status}`);
            }

            if (data.success) {
                // Добавляем сообщение в чат
                addMessageToChat(data);

                // Очищаем поля
                messageInput.value = '';
                selectedFiles = [];
                updateFilePreview();
                updateSendButton();

                // Прокручиваем вниз
                if (chatBody) {
                    chatBody.scrollTop = chatBody.scrollHeight;
                }
            } else {
                throw new Error(data.error || 'Неизвестная ошибка');
            }
        } catch (error) {
            console.error('Ошибка отправки:', error);
            alert('Не удалось отправить сообщение: ' + error.message);
        } finally {
            sendButton.innerHTML = originalHTML;
            sendButton.style.opacity = '1';
            sendButton.style.pointerEvents = 'auto';
            updateSendButton();
        }
    }

    function addMessageToChat(data) {
        if (!chatBody) return;

        const messageDiv = document.createElement('div');
        messageDiv.className = 'message-feed media mt-0 own-message';

        let contentHTML = '';

        // Добавляем текст (только один раз)
        if (data.content) {
            contentHTML += `<div class="mf-content">${escapeHtml(data.content)}</div>`;
        }

        // Добавляем ВСЕ файлы
        if (data.files && data.files.length > 0) {
            data.files.forEach(file => {
                const isImage = file.type === 'image';
                const fileIcon = isImage ? '🖼️' : getFileIcon(file.name || '');
                const fileUrl = file.url || file.file_url;
                const fileName = file.name || file.file_name || 'Файл';
                const fileSize = file.size || file.file_size || 0;

                contentHTML += `
                    <div class="file-attachment" style="margin-top: 5px; padding: 8px 12px; background: rgba(0,0,0,0.05); border-radius: 8px; display: inline-flex; align-items: center; gap: 10px; max-width: 100%;">
                        ${isImage
                            ? `<img src="${fileUrl}" alt="${fileName}" style="max-width: 200px; max-height: 200px; border-radius: 8px; cursor: pointer;" onclick="window.open('${fileUrl}', '_blank')">`
                            : `
                                <span style="font-size: 28px;">${fileIcon}</span>
                                <div style="display: flex; flex-direction: column;">
                                    <span style="font-weight: 500; font-size: 14px;">${escapeHtml(fileName)}</span>
                                    <span style="font-size: 11px; color: #6c757d;">${formatFileSize(fileSize)}</span>
                                    <a href="${fileUrl}" target="_blank" style="color: #007bff; text-decoration: none; font-size: 13px;">📥 Скачать</a>
                                </div>
                            `
                        }
                    </div>
                `;
            });
        } else if (data.file_url) {
            // Обратная совместимость: если есть только один файл в старом формате
            const isImage = data.message_type === 'image';
            const fileIcon = isImage ? '🖼️' : getFileIcon(data.file_name || '');

            contentHTML += `
                <div class="file-attachment" style="margin-top: 5px; padding: 8px 12px; background: rgba(0,0,0,0.05); border-radius: 8px; display: inline-flex; align-items: center; gap: 10px; max-width: 100%;">
                    ${isImage
                        ? `<img src="${data.file_url}" alt="${data.file_name}" style="max-width: 200px; max-height: 200px; border-radius: 8px; cursor: pointer;" onclick="window.open('${data.file_url}', '_blank')">`
                        : `
                            <span style="font-size: 28px;">${fileIcon}</span>
                            <div style="display: flex; flex-direction: column;">
                                <span style="font-weight: 500; font-size: 14px;">${escapeHtml(data.file_name || 'Файл')}</span>
                                <span style="font-size: 11px; color: #6c757d;">${formatFileSize(data.file_size)}</span>
                                <a href="${data.file_url}" target="_blank" style="color: #007bff; text-decoration: none; font-size: 13px;">📥 Скачать</a>
                            </div>
                        `
                    }
                </div>
            `;
        }

        messageDiv.innerHTML = `
            <div class="media-body">
                ${contentHTML}
                <small class="mf-date">
                    <i class="fa fa-clock-o"></i> Только что
                    <span class="message-status">✓ Доставлено</span>
                </small>
            </div>
        `;

        chatBody.appendChild(messageDiv);
    }

    // ===== ОБРАБОТЧИКИ СОБЫТИЙ =====
    if (sendButton) {
        sendButton.addEventListener('click', function(e) {
            e.preventDefault();
            sendMessage();
        });
    }

    if (messageInput) {
        messageInput.addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
            }
        });
    }

    // ===== DRAG AND DROP =====
    const mainChatFooter = document.querySelector('.main-chat-footer');
    if (mainChatFooter) {
        mainChatFooter.addEventListener('dragover', function(e) {
            e.preventDefault();
            this.style.borderColor = '#007bff';
            this.style.backgroundColor = 'rgba(0,123,255,0.05)';
            this.style.borderRadius = '8px';
        });

        mainChatFooter.addEventListener('dragleave', function(e) {
            e.preventDefault();
            this.style.borderColor = '';
            this.style.backgroundColor = '';
            this.style.borderRadius = '';
        });

        mainChatFooter.addEventListener('drop', function(e) {
            e.preventDefault();
            this.style.borderColor = '';
            this.style.backgroundColor = '';
            this.style.borderRadius = '';

            const files = Array.from(e.dataTransfer.files);
            if (files.length > 0) {
                processFiles(files);
            }
        });
    }

    // ===== ИНИЦИАЛИЗАЦИЯ =====
    updateSendButton();
    if (chatBody) {
        chatBody.scrollTop = chatBody.scrollHeight;
    }

    console.log('Чат инициализирован. Можно отправлять множественные файлы!');
});