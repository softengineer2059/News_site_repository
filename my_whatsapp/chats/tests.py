@login_required
def send_message_api(request):
    """
    API для отправки сообщения с поддержкой файлов
    """
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)

    user = request.user
    chat_id = request.POST.get('chat_id')
    content = request.POST.get('content', '').strip()
    message_type = request.POST.get('message_type', 'text')

    if not chat_id:
        return JsonResponse({'error': 'Chat ID required'}, status=400)

    try:
        chat = Chat.objects.get(id=chat_id, participants=user)
    except Chat.DoesNotExist:
        return JsonResponse({'error': 'Chat not found'}, status=404)

    # Создаем сообщение
    message = Message.objects.create(
        chat=chat,
        sender=user,
        content=content or '',  # Может быть пустым, если есть файл
        message_type=message_type,
        is_delivered=True,
    )

    # Обработка загруженного файла
    file = request.FILES.get('file')
    if file:
        # Определяем тип файла
        file_type = detect_file_type(file)

        # Если тип не определен, определяем по расширению
        if not file_type:
            ext = os.path.splitext(file.name)[1].lower()
            if ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg']:
                file_type = 'image'
            elif ext in ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt', '.csv']:
                file_type = 'document'
            elif ext in ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv']:
                file_type = 'video'
            elif ext in ['.mp3', '.wav', '.ogg', '.aac', '.flac']:
                file_type = 'audio'

        # Сохраняем файл
        file_path = default_storage.save(f'chat_files/{file.name}', ContentFile(file.read()))
        message.file = file_path

        # Обновляем тип сообщения
        if file_type in ['image', 'video', 'audio', 'document']:
            message.message_type = file_type
        elif file_type == 'text':
            message.message_type = 'document'  # текстовые файлы как документы

    # Если нет контента и нет файла - ошибка
    if not message.content and not message.file:
        message.delete()
        return JsonResponse({'error': 'Content or file required'}, status=400)

    message.save()

    # Обновляем время чата
    chat.updated_at = timezone.now()
    chat.save(update_fields=['updated_at'])

    # Создаем статусы для всех участников
    for participant in chat.participants.all():
        MessageStatus.objects.create(
            message=message,
            user=participant,
            is_read=participant == user
        )

    # Формируем ответ
    response_data = {
        'success': True,
        'message_id': message.id,
        'sender': user.username,
        'content': message.content,
        'message_type': message.message_type,
        'created_at': message.created_at.strftime('%d.%m.%Y %H:%M'),
        'file_url': message.file.url if message.file else None,
        'file_name': os.path.basename(message.file.name) if message.file else None,
        'file_size': message.file.size if message.file else None,
    }

    return JsonResponse(response_data)