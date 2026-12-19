from django.db import migrations, models

MODELS = ("contactmessage", "order", "productreview", "productquestion")


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0048_infopage"),
    ]

    operations = [
        operation
        for model in MODELS
        for operation in (
            migrations.AddField(
                model_name=model,
                name="consent_at",
                field=models.DateTimeField(
                    blank=True, null=True, verbose_name="Согласие получено"
                ),
            ),
            migrations.AddField(
                model_name=model,
                name="consent_version",
                field=models.CharField(
                    blank=True, default="", max_length=20, verbose_name="Редакция политики"
                ),
            ),
        )
    ]
