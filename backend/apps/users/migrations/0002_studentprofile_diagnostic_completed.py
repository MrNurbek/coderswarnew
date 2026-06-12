from django.db import migrations, models


def mark_existing_users_done(apps, schema_editor):
    """Mavjud barcha talabalar uchun diagnostic_completed=True."""
    StudentProfile = apps.get_model('users', 'StudentProfile')
    StudentProfile.objects.update(diagnostic_completed=True)


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='studentprofile',
            name='diagnostic_completed',
            field=models.BooleanField(default=False),
        ),
        migrations.AlterField(
            model_name='studentprofile',
            name='character',
            field=models.CharField(
                max_length=20,
                choices=[
                    ('warrior',     'Warrior ⚔️'),
                    ('ranger',      'Ranger 🏹'),
                    ('sorceress',   'Sorceress 🔮'),
                    ('knight',      'Knight 🛡️'),
                    ('lady_knight', 'Lady Knight ⚜️'),
                ],
                null=True,
                blank=True,
                default=None,
            ),
        ),
        # Mavjud foydalanuvchilar uchun diagnostic_completed=True
        migrations.RunPython(mark_existing_users_done, reverse_code=migrations.RunPython.noop),
    ]
