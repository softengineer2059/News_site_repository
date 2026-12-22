// Превью аватара
    function previewAvatar(input) {
        const preview = document.getElementById('avatarPreview');
        if (input.files && input.files[0]) {
            const reader = new FileReader();
            reader.onload = function(e) {
                preview.src = e.target.result;
                preview.style.display = 'block';
            };
            reader.readAsDataURL(input.files[0]);
        }
    }

    // Обновление счетчика выбранных участников
    document.querySelectorAll('input[name="participants"]').forEach(checkbox => {
        checkbox.addEventListener('change', updateSelectedCount);
    });

    function updateSelectedCount() {
        const checked = document.querySelectorAll('input[name="participants"]:checked').length;
        document.getElementById('selectedCount').textContent = `Выбрано: ${checked} участников`;
    }

    // Поиск участников
    document.getElementById('searchParticipants').addEventListener('input', function() {
        const query = this.value.toLowerCase();
        const items = document.querySelectorAll('.participant-item');
        items.forEach(item => {
            const username = item.dataset.username;
            if (username.includes(query)) {
                item.style.display = 'flex';
            } else {
                item.style.display = 'none';
            }
        });
    });

    // Отправка формы через AJAX
    document.getElementById('createGroupForm').addEventListener('submit', async function(e) {
        e.preventDefault();

        const submitBtn = document.getElementById('submitBtn');
        const errorDiv = document.getElementById('errorMessage');
        errorDiv.classList.remove('show');
        errorDiv.textContent = '';

        // Валидация
        const name = document.getElementById('groupName').value.trim();
        if (!name) {
            showError('Введите название группы');
            return;
        }

        const selected = document.querySelectorAll('input[name="participants"]:checked');
        if (selected.length === 0) {
            showError('Выберите хотя бы одного участника');
            return;
        }

        submitBtn.disabled = true;
        submitBtn.textContent = 'Создание...';

        try {
            const formData = new FormData(this);

            const response = await fetch('/create-group/', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
                },
                body: formData
            });

            const data = await response.json();

            if (data.success) {
                // Перенаправляем на чат
                window.location.href = data.redirect_url || '/';
            } else {
                showError(data.error || 'Ошибка создания группы');
                submitBtn.disabled = false;
                submitBtn.textContent = 'Создать группу';
            }
        } catch (error) {
            console.error('Error:', error);
            showError('Ошибка соединения с сервером');
            submitBtn.disabled = false;
            submitBtn.textContent = 'Создать группу';
        }
    });

    function showError(message) {
        const errorDiv = document.getElementById('errorMessage');
        errorDiv.textContent = message;
        errorDiv.classList.add('show');
        setTimeout(() => {
            errorDiv.classList.remove('show');
        }, 5000);
    }