from django.db import migrations


def add_columns_safe(apps, schema_editor):
    """Aggiunge tournament_type e winner_id solo se non esistono già."""
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("PRAGMA table_info(mazzi_tournament)")
        existing = {row[1] for row in cursor.fetchall()}

    if "tournament_type" not in existing:
        schema_editor.execute(
            "ALTER TABLE mazzi_tournament "
            "ADD COLUMN tournament_type VARCHAR(16) "
            "DEFAULT 'TOURNAMENT'"
        )
    if "winner_id" not in existing:
        schema_editor.execute(
            "ALTER TABLE mazzi_tournament "
            "ADD COLUMN winner_id BIGINT REFERENCES accounts_user(id)"
        )


def remove_columns(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("tournaments", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(add_columns_safe, remove_columns),
    ]
