"""Hidden drafts of the privacy policy and the public offer.

The company fills in the places in square brackets in the admin panel and publishes them."""

from pathlib import Path

from django.db import migrations

TEXTS = Path(__file__).resolve().parent.parent / "legal_texts"
PAGES = (
    ("privacy", "Политика конфиденциальности", 90),
    ("offer", "Публичная оферта", 91),
)


def create_pages(apps, schema_editor):
    InfoPage = apps.get_model("api", "InfoPage")
    for slug, title, order in PAGES:
        InfoPage.objects.get_or_create(
            slug=slug,
            defaults={
                "title": title,
                "order": order,
                "is_published": False,
                "content": (TEXTS / f"{slug}.txt").read_text(encoding="utf-8").strip(),
            },
        )


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0049_consent"),
    ]

    operations = [migrations.RunPython(create_pages, migrations.RunPython.noop)]
