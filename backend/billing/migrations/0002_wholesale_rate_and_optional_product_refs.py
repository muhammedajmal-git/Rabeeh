# Generated migration renaming official_rate -> wholesale_rate and supporting optional SKU/unit snapshots.

from django.db import migrations, models


def forwards_rate_mode(apps, schema_editor):
    InvoiceItem = apps.get_model('billing', 'InvoiceItem')
    InvoiceItem.objects.filter(rate_mode='official').update(rate_mode='wholesale')


def backwards_rate_mode(apps, schema_editor):
    InvoiceItem = apps.get_model('billing', 'InvoiceItem')
    InvoiceItem.objects.filter(rate_mode='wholesale').update(rate_mode='official')


class Migration(migrations.Migration):

    dependencies = [
        ('billing', '0001_initial'),
    ]

    operations = [
        migrations.RenameField(
            model_name='invoice',
            old_name='official_rate_enabled',
            new_name='wholesale_rate_enabled',
        ),
        migrations.RenameField(
            model_name='invoiceitem',
            old_name='official_rate_snapshot',
            new_name='wholesale_rate_snapshot',
        ),
        migrations.AlterField(
            model_name='invoiceitem',
            name='product_code',
            field=models.CharField(blank=True, default='', max_length=60),
        ),
        migrations.AlterField(
            model_name='invoiceitem',
            name='unit_symbol',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        migrations.AlterField(
            model_name='invoiceitem',
            name='rate_mode',
            field=models.CharField(
                choices=[('wholesale', 'Wholesale'), ('retail', 'Retail'), ('custom', 'Custom')],
                default='retail',
                max_length=20,
            ),
        ),
        migrations.RunPython(forwards_rate_mode, backwards_rate_mode),
    ]
