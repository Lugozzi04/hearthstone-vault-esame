from django.db import migrations, models


def add_tournament_fk_safe(apps, schema_editor):
    with schema_editor.connection.cursor() as cursor:
        cursor.execute("PRAGMA table_info(mazzi_tournamentmessage)")
        existing = {row[1] for row in cursor.fetchall()}

    if "tournament_id" not in existing:
        schema_editor.execute(
            "ALTER TABLE mazzi_tournamentmessage "
            "ADD COLUMN tournament_id BIGINT REFERENCES mazzi_tournament(id)"
        )


def remove_tournament_fk(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("tournaments", "0002_add_tournament_type"),
    ]

    operations = [
        migrations.RunPython(add_tournament_fk_safe, remove_tournament_fk),
    ]
