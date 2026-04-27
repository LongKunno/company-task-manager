from django.db import migrations


TASK_SEARCH_INDEX_SQL = """
CREATE INDEX IF NOT EXISTS task_search_vector_idx
ON tasks_task
USING GIN (
    (
        setweight(to_tsvector('simple'::regconfig, coalesce(title, '')), 'A') ||
        setweight(to_tsvector('simple'::regconfig, coalesce(description, '')), 'B')
    )
);
"""

DROP_TASK_SEARCH_INDEX_SQL = "DROP INDEX IF EXISTS task_search_vector_idx;"


def create_task_search_index(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(TASK_SEARCH_INDEX_SQL)


def drop_task_search_index(apps, schema_editor):
    if schema_editor.connection.vendor != "postgresql":
        return
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(DROP_TASK_SEARCH_INDEX_SQL)


class Migration(migrations.Migration):
    dependencies = [
        ("tasks", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_task_search_index, drop_task_search_index),
    ]
