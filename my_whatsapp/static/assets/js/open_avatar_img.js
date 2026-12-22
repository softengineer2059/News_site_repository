(function () {
            'use strict';

            const lightbox = document.getElementById('avatar-lightbox');
            const lightboxImg = document.getElementById('avatarLightboxImg');
            const closeBtn = document.getElementById('avatarLightboxClose');

            if (!lightbox || !lightboxImg) return;

            // Открыть лайтбокс
            function openLightbox(url) {
                lightboxImg.src = url;
                lightbox.classList.add('open');
                lightbox.setAttribute('aria-hidden', 'false');
                document.body.style.overflow = 'hidden'; // блокируем прокрутку страницы
            }

            // Закрыть лайтбокс
            function closeLightbox() {
                lightbox.classList.remove('open');
                lightbox.setAttribute('aria-hidden', 'true');
                lightboxImg.src = '';
                document.body.style.overflow = '';       // возвращаем прокрутку
            }

            // Делегирование: клик по любому аватару с data-avatar-url
            document.addEventListener('click', function (e) {
                const avatar = e.target.closest('img[data-avatar-url]');
                if (avatar) {
                    e.preventDefault();
                    e.stopPropagation();
                    openLightbox(avatar.getAttribute('data-avatar-url'));
                }
            });

            // Закрытие по кнопке
            closeBtn?.addEventListener('click', closeLightbox);

            // Закрытие по клику на тёмный фон (не на саму картинку)
            lightbox.addEventListener('click', function (e) {
                if (e.target === lightbox) closeLightbox();
            });

            // Закрытие по ESC
            document.addEventListener('keydown', function (e) {
                if (e.key === 'Escape' && lightbox.classList.contains('open')) {
                    closeLightbox();
                }
            });
        })();