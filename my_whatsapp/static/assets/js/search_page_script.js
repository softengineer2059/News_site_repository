document.addEventListener('DOMContentLoaded', function() {
        const searchInput = document.getElementById('searchInput');
        const searchBtn = document.getElementById('searchBtn');
        const resultsList = document.getElementById('resultsList');
        const emptyState = document.getElementById('emptyState');
        const loadingSpinner = document.getElementById('loadingSpinner');
        const searchStats = document.getElementById('searchStats');
        const totalResults = document.getElementById('totalResults');
        const searchTabs = document.getElementById('searchTabs');

        let currentQuery = '';
        let currentTab = 'all';
        let results = null;

        // Функция поиска
        function performSearch(query) {
            if (!query.trim()) {
                resetSearch();
                return;
            }

            currentQuery = query.trim();

            // Показываем загрузку
            loadingSpinner.style.display = 'block';
            resultsList.innerHTML = '';
            emptyState.style.display = 'none';
            searchStats.style.display = 'none';
            searchTabs.style.display = 'none';

            fetch(`/search-api/?q=${encodeURIComponent(currentQuery)}`)
                .then(response => response.json())
                .then(data => {
                    loadingSpinner.style.display = 'none';

                    if (data.error) {
                        showError(data.error);
                        return;
                    }

                    results = data;
                    displayResults(data, currentTab);
                })
                .catch(error => {
                    loadingSpinner.style.display = 'none';
                    console.error('Error:', error);
                    showError('Произошла ошибка при поиске');
                });
        }

        // Отображение результатов
        function displayResults(data, tab) {
            searchStats.style.display = 'block';
            totalResults.textContent = data.total;

            // Обновляем счетчики вкладок
            document.getElementById('allCount').textContent = data.total;
            document.getElementById('contactsCount').textContent = data.contacts ? data.contacts.length : 0;
            document.getElementById('messagesCount').textContent = data.messages ? data.messages.length : 0;
            document.getElementById('groupsCount').textContent = data.groups ? data.groups.length : 0;

            // Показываем вкладки
            searchTabs.style.display = 'flex';

            // Фильтруем результаты по вкладке
            let items = [];
            let title = '';

            switch(tab) {
                case 'contacts':
                    items = data.contacts || [];
                    title = 'Контакты';
                    break;
                case 'messages':
                    items = data.messages || [];
                    title = 'Сообщения';
                    break;
                case 'groups':
                    items = data.groups || [];
                    title = 'Группы';
                    break;
                default:
                    // Все результаты в одном списке
                    items = [
                        ...(data.contacts || []).map(item => ({ ...item, type: 'contact' })),
                        ...(data.messages || []).map(item => ({ ...item, type: 'message' })),
                        ...(data.groups || []).map(item => ({ ...item, type: 'group' }))
                    ];
                    title = 'Все результаты';
            }

            // Сортируем по времени (для сообщений)
            if (tab === 'messages' || tab === 'all') {
                items.sort((a, b) => {
                    if (a.created_at && b.created_at) {
                        return new Date(b.created_at) - new Date(a.created_at);
                    }
                    return 0;
                });
            }

            // Отображаем
            if (items.length === 0) {
                resultsList.innerHTML = `
                    <div class="empty-state">
                        <div class="icon">😕</div>
                        <h4>Ничего не найдено</h4>
                        <p>По запросу "${currentQuery}" ничего не найдено</p>
                    </div>
                `;
                return;
            }

            let html = '';
            items.forEach(item => {
                html += renderResultItem(item);
            });

            resultsList.innerHTML = html;
        }

        // Рендер одного результата
        function renderResultItem(item) {
            let avatarHtml = '';
            let titleHtml = '';
            let subtitleHtml = '';
            let metaHtml = '';
            let linkUrl = '';

            if (item.type === 'contact') {
                // Контакт
                avatarHtml = item.avatar ?
                    `<img src="${item.avatar}" alt="${item.username}">` :
                    item.username.charAt(0).toUpperCase();

                titleHtml = `
                    <span>${item.username}</span>
                    <span class="badge-type contact">Контакт</span>
                    ${item.is_online ? '<span class="online">🟢 Онлайн</span>' : ''}
                `;

                subtitleHtml = `
                    ${item.phone || ''} • ${item.email || ''}
                    ${item.bio ? `• ${item.bio}` : ''}
                `;

                metaHtml = `
                    <div class="${item.is_online ? 'online' : 'offline'}">
                        ${item.is_online ? '🟢 Онлайн' : '🔴 Офлайн'}
                    </div>
                `;

                linkUrl = item.chat_id ? `/?chat_id=${item.chat_id}` : '#';

            } else if (item.type === 'message') {
                // Сообщение
                avatarHtml = item.chat_avatar ?
                    `<img src="${item.chat_avatar}" alt="${item.chat_name}">` :
                    item.chat_name.charAt(0).toUpperCase();

                const chatIcon = item.chat_type === 'group' ? '👥' : '💬';

                titleHtml = `
                    <span>${item.chat_name}</span>
                    <span class="badge-type message">Сообщение</span>
                    <span style="font-size: 12px; color: #6c757d;">от ${item.sender}</span>
                `;

                // Подсветка найденного слова
                let preview = item.content_preview || item.content;
                if (currentQuery) {
                    const regex = new RegExp(`(${currentQuery.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})`, 'gi');
                    preview = preview.replace(regex, '<span class="highlight">$1</span>');
                }

                subtitleHtml = `
                    ${chatIcon} ${preview}
                    ${item.file_url ? '📎 Файл' : ''}
                `;

                const date = new Date(item.created_at);
                metaHtml = `
                    <div class="time">${date.toLocaleDateString()} ${date.toLocaleTimeString()}</div>
                    <div class="status">${item.is_owner ? 'Ваше' : ''}</div>
                `;

                linkUrl = `/?chat_id=${item.chat_id}`;

            } else if (item.type === 'group') {
                // Группа
                avatarHtml = item.avatar ?
                    `<img src="${item.avatar}" alt="${item.name}">` :
                    '👥';

                titleHtml = `
                    <span>${item.name}</span>
                    <span class="badge-type group">Группа</span>
                `;

                subtitleHtml = `
                    ${item.participants_count || 0} участников
                    ${item.last_message ? `• Последнее сообщение: ${item.last_message.content_preview || item.last_message.content}` : ''}
                `;

                const date = new Date(item.updated_at);
                metaHtml = `
                    <div class="time">${date.toLocaleDateString()}</div>
                `;

                linkUrl = `/?chat_id=${item.id}`;
            }

            return `
                <a href="${linkUrl}" class="result-item">
                    <div class="avatar">${avatarHtml}</div>
                    <div class="content">
                        <div class="title">${titleHtml}</div>
                        <div class="subtitle">${subtitleHtml}</div>
                    </div>
                    <div class="meta">${metaHtml}</div>
                </a>
            `;
        }

        // Сброс поиска
        function resetSearch() {
            resultsList.innerHTML = '';
            emptyState.style.display = 'block';
            searchStats.style.display = 'none';
            searchTabs.style.display = 'none';
            document.getElementById('allCount').textContent = '0';
            document.getElementById('contactsCount').textContent = '0';
            document.getElementById('messagesCount').textContent = '0';
            document.getElementById('groupsCount').textContent = '0';
        }

        // Показать ошибку
        function showError(message) {
            resultsList.innerHTML = `
                <div class="empty-state">
                    <div class="icon">⚠️</div>
                    <h4>Ошибка</h4>
                    <p>${message}</p>
                </div>
            `;
        }

        // Быстрый поиск
        window.quickSearch = function(query) {
            searchInput.value = query;
            performSearch(query);
        };

        // Обработчики событий
        searchBtn.addEventListener('click', function() {
            performSearch(searchInput.value);
        });

        searchInput.addEventListener('keydown', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                performSearch(this.value);
            }
        });

        // Переключение вкладок
        document.querySelectorAll('.search-tabs button').forEach(btn => {
            btn.addEventListener('click', function() {
                document.querySelectorAll('.search-tabs button').forEach(b => b.classList.remove('active'));
                this.classList.add('active');
                currentTab = this.dataset.tab;

                if (results) {
                    displayResults(results, currentTab);
                }
            });
        });

        // Если есть GET параметр q
        const urlParams = new URLSearchParams(window.location.search);
        const initialQuery = urlParams.get('q');
        if (initialQuery) {
            searchInput.value = initialQuery;
            performSearch(initialQuery);
        }

        // Автофокус
        searchInput.focus();
    });