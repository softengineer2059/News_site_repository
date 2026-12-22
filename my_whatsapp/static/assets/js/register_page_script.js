document.addEventListener('DOMContentLoaded', function() {
        // ===== ПРЕВЬЮ АВАТАРА =====
        document.getElementById('id_avatar').addEventListener('change', function(e) {
            const preview = document.getElementById('avatarPreview');
            if (this.files && this.files[0]) {
                const reader = new FileReader();
                reader.onload = function(ev) {
                    preview.src = ev.target.result;
                    preview.classList.add('show');
                };
                reader.readAsDataURL(this.files[0]);
            } else {
                preview.classList.remove('show');
                preview.src = '';
            }
        });

        // ===== ВАЛИДАЦИЯ ПОЛЕЙ В РЕАЛЬНОМ ВРЕМЕНИ =====
        const fields = ['username', 'email', 'phone'];

        fields.forEach(field => {
            const input = document.getElementById(`id_${field}`);
            const errorDiv = document.getElementById(`${field}-error`);
            const validDiv = document.getElementById(`${field}-valid`);

            if (input) {
                let timeoutId;

                input.addEventListener('input', function() {
                    clearTimeout(timeoutId);
                    const value = this.value.trim();

                    if (value.length < 2) {
                        this.classList.remove('is-valid', 'is-invalid');
                        if (errorDiv) errorDiv.classList.remove('show');
                        if (validDiv) validDiv.classList.remove('show');
                        return;
                    }

                    timeoutId = setTimeout(() => {
                        checkAvailability(field, value);
                    }, 500);
                });
            }
        });

        // ===== ПРОВЕРКА ДОСТУПНОСТИ =====
        function checkAvailability(field, value) {
            const input = document.getElementById(`id_${field}`);
            const errorDiv = document.getElementById(`${field}-error`);
            const validDiv = document.getElementById(`${field}-valid`);

            fetch(`/accounts/check-availability/?field=${field}&value=${encodeURIComponent(value)}`)
                .then(response => response.json())
                .then(data => {
                    if (data.is_available !== undefined) {
                        if (data.is_available) {
                            input.classList.remove('is-invalid');
                            input.classList.add('is-valid');
                            if (errorDiv) errorDiv.classList.remove('show');
                            if (validDiv) {
                                validDiv.textContent = data.message || '✅ Доступно';
                                validDiv.classList.add('show');
                            }
                        } else {
                            input.classList.remove('is-valid');
                            input.classList.add('is-invalid');
                            if (validDiv) validDiv.classList.remove('show');
                            if (errorDiv) {
                                errorDiv.textContent = data.message || '❌ Недоступно';
                                errorDiv.classList.add('show');
                            }
                        }
                    } else if (data.error) {
                        console.error('Error:', data.error);
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                });
        }

        // ===== ПРОВЕРКА СИЛЫ ПАРОЛЯ =====
        document.getElementById('id_password1').addEventListener('input', function() {
            const password = this.value;
            const strengthBar = document.getElementById('passwordStrength');
            const strengthText = document.getElementById('passwordStrengthText');

            if (password.length === 0) {
                strengthBar.className = 'password-strength';
                strengthText.textContent = '';
                return;
            }

            let strength = 0;

            // Длина
            if (password.length >= 8) strength += 1;
            if (password.length >= 12) strength += 1;

            // Содержит цифры
            if (/\d/.test(password)) strength += 1;

            // Содержит буквы в разных регистрах
            if (/[a-z]/.test(password) && /[A-Z]/.test(password)) strength += 1;

            // Содержит спецсимволы
            if (/[^a-zA-Z0-9]/.test(password)) strength += 1;

            let level = 'weak';
            let text = 'Слабый';

            if (strength >= 4) {
                level = 'strong';
                text = 'Сильный';
            } else if (strength >= 2) {
                level = 'medium';
                text = 'Средний';
            }

            strengthBar.className = `password-strength ${level}`;
            strengthText.textContent = `Надежность пароля: ${text}`;
            strengthText.style.color = level === 'strong' ? '#28a745' :
                                       level === 'medium' ? '#ffc107' : '#dc3545';
        });

        // ===== ПРОВЕРКА СОВПАДЕНИЯ ПАРЛЕЙ =====
        document.getElementById('id_password2').addEventListener('input', function() {
            const password1 = document.getElementById('id_password1').value;
            const password2 = this.value;
            const errorDiv = document.getElementById('password2-error');

            if (password2.length === 0) {
                this.classList.remove('is-valid', 'is-invalid');
                errorDiv.classList.remove('show');
                return;
            }

            if (password1 === password2) {
                this.classList.remove('is-invalid');
                this.classList.add('is-valid');
                errorDiv.classList.remove('show');
            } else {
                this.classList.remove('is-valid');
                this.classList.add('is-invalid');
                errorDiv.textContent = 'Пароли не совпадают';
                errorDiv.classList.add('show');
            }
        });

        // ===== ОТПРАВКА ФОРМЫ =====
        document.getElementById('registerForm').addEventListener('submit', function(e) {
            const btn = document.getElementById('registerBtn');
            btn.disabled = true;
            btn.innerHTML = '<span class="loading-spinner"></span> Создание...';
        });

        // ===== МАСКА ДЛЯ ТЕЛЕФОНА =====
        const phoneInput = document.getElementById('id_phone');
        if (phoneInput) {
            phoneInput.addEventListener('input', function() {
                // Удаляем все нецифровые символы, кроме +
                let value = this.value.replace(/[^\d+]/g, '');
                this.value = value;
            });
        }
    });