document.getElementById('file-input').addEventListener('change', function(e) {
					if (this.files && this.files[0]) {
						// Проверка размера
						if (this.files[0].size > 5 * 1024 * 1024) {
							alert('Файл слишком большой. Максимум 5MB.');
							this.value = '';
							return;
						}

						// Превью
						const reader = new FileReader();
						reader.onload = function(ev) {
							document.getElementById('preview-img').src = ev.target.result;
							document.getElementById('avatar-preview').style.display = 'block';
						};
						reader.readAsDataURL(this.files[0]);

						// Автоматическая отправка формы
						document.getElementById('avatar-form').submit();
					}
				});