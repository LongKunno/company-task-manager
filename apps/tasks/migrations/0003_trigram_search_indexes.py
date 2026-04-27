from django.conf import settings
from django.db import migrations


def _model_for_setting(apps, dotted_path):
    app_label, model_name = dotted_path.split(".", 1)
    return apps.get_model(app_label, model_name)


def create_trigram_indexes(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return

    Task = apps.get_model("tasks", "Task")
    Project = apps.get_model("projects", "Project")
    User = _model_for_setting(apps, settings.AUTH_USER_MODEL)
    quote = schema_editor.quote_name
    specs = [
        ("task_title_trgm_idx", Task, "title"),
        ("task_description_trgm_idx", Task, "description"),
        ("project_name_trgm_idx", Project, "name"),
        ("user_username_trgm_idx", User, "username"),
    ]

    with schema_editor.connection.cursor() as cursor:
        cursor.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm;")
        for index_name, model, field_name in specs:
            table_name = quote(model._meta.db_table)
            column_name = quote(model._meta.get_field(field_name).column)
            cursor.execute(
                f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {quote(index_name)} "
                f"ON {table_name} USING GIN ({column_name} gin_trgm_ops);"
            )


def drop_trigram_indexes(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return

    quote = schema_editor.quote_name
    with schema_editor.connection.cursor() as cursor:
        for index_name in (
            "user_username_trgm_idx",
            "project_name_trgm_idx",
            "task_description_trgm_idx",
            "task_title_trgm_idx",
        ):
            cursor.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {quote(index_name)};")


class Migration(migrations.Migration):
    atomic = False

    dependencies = [
        ("tasks", "0002_task_search_index"),
        ("projects", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(create_trigram_indexes, drop_trigram_indexes),
    ]
