from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0050_legal_pages"),
    ]

    operations = [
        migrations.AddField(
            model_name="contactinfo",
            name="company_name",
            field=models.CharField(
                blank=True, default="", max_length=200, verbose_name="Юридическое название"
            ),
        ),
        migrations.AddField(
            model_name="contactinfo",
            name="tax_id",
            field=models.CharField(blank=True, default="", max_length=20, verbose_name="ИНН"),
        ),
        migrations.AddField(
            model_name="contactinfo",
            name="legal_address",
            field=models.TextField(blank=True, default="", verbose_name="Юридический адрес"),
        ),
    ]
