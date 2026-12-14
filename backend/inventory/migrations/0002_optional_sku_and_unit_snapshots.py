# Generated migration allowing optional product_code and unit_symbol on StockMovement snapshots.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('inventory', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='stockmovement',
            name='product_code',
            field=models.CharField(blank=True, default='', max_length=60),
        ),
        migrations.AlterField(
            model_name='stockmovement',
            name='unit_symbol',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
    ]
