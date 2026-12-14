# Generated migration renaming default_official_rate -> default_wholesale_rate.

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('settings_app', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(
            model_name='applicationsetting',
            old_name='default_official_rate',
            new_name='default_wholesale_rate',
        ),
    ]
