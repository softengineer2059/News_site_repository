document.addEventListener('DOMContentLoaded', function() {
    const modal = document.getElementById('statusModal');
    const modalImg = document.getElementById('modalStatusImg');
    const modalText = document.getElementById('modalStatusText');
    const closeBtn = document.getElementById('closeStatusModal');

    // Открытие окна при клике на иконку статуса
    document.querySelectorAll('.open-status-btn').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            
            const text = this.getAttribute('data-status-text');
            const imgUrl = this.getAttribute('data-status-image');

            modalText.textContent = text ? text : 'Текст статуса отсутствует';

            if (imgUrl) {
                modalImg.src = imgUrl;
                modalImg.style.display = 'block';
            } else {
                modalImg.src = '';
                modalImg.style.display = 'none';
            }

            modal.style.display = 'flex';
        });
    });

    // Закрытие по крестику
    closeBtn.addEventListener('click', function() {
        modal.style.display = 'none';
    });

    // Закрытие по клику на тёмный фон вокруг окна
    modal.addEventListener('click', function(e) {
        if (e.target === modal) {
            modal.style.display = 'none';
        }
    });
});
