#для создания визуализации моделей
import os
import django
from django.apps import apps
from django.db import models

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'my_whatsapp.settings')
django.setup()


def generate_plantuml():
    """Генерирует PlantUML диаграмму классов"""
    uml = ["@startuml"]
    uml.append("!define TABLE(x) class x << (T,#FFAAAA) >>")
    uml.append("!define PK(x) <u>x</u>")
    uml.append("!define FK(x) x")

    for app_config in apps.get_app_configs():
        if app_config.name in ['accounts', 'chats']:
            for model in app_config.get_models():
                class_name = model.__name__
                uml.append(f"\nTABLE({class_name}) {{")

                # Поля
                fields = model._meta.get_fields()
                for field in fields:
                    if not field.auto_created:
                        if field.primary_key:
                            uml.append(f"    PK({field.name})")
                        elif isinstance(field, models.ForeignKey):
                            uml.append(f"    FK({field.name})")
                        else:
                            uml.append(f"    {field.name}")

                uml.append("}")

                # Связи
                for field in fields:
                    if isinstance(field, models.ForeignKey):
                        related = field.related_model.__name__
                        uml.append(f"{class_name} ||--o| {related}")
                    elif isinstance(field, models.ManyToManyField):
                        related = field.related_model.__name__
                        uml.append(f"{class_name} ||--o| {related}")

    uml.append("@enduml")

    # Сохраняем в файл
    with open('models_diagram.puml', 'w', encoding='utf-8') as f:
        f.write('\n'.join(uml))

    print("✅ PlantUML диаграмма создана в models_diagram.puml")
    print("📌 Используйте https://www.plantuml.com/plantuml/uml/ для просмотра")


if __name__ == '__main__':
    generate_plantuml()