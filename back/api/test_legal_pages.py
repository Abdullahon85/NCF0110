"""Drafts of the privacy policy and the public offer created by migration 0050."""

from importlib import import_module

from django.apps import apps
from django.contrib.auth.models import User
from django.core.cache import caches
from django.test import TestCase
from rest_framework.test import APIClient

from .models import InfoPage

create_pages = import_module("api.migrations.0050_legal_pages").create_pages


class LegalPagesTest(TestCase):
    def setUp(self):
        for c in caches.all(initialized_only=False):
            c.clear()
        self.admin = APIClient()
        self.admin.force_authenticate(
            User.objects.create_user("staff", password="pw-staff-123", is_staff=True)
        )

    def _patch(self, slug, data):
        page = InfoPage.objects.get(slug=slug)
        return self.admin.patch(f"/api/admin/pages/{page.pk}/", data, format="json")

    def test_drafts_exist_and_are_hidden(self):
        for slug in ("privacy", "offer"):
            page = InfoPage.objects.get(slug=slug)
            self.assertFalse(page.is_published)
            self.assertIn("[ПОЛНОЕ НАИМЕНОВАНИЕ КОМПАНИИ]", page.content)
            self.assertEqual(self.client.get(f"/api/pages/{slug}/").status_code, 404)

    def test_existing_page_is_not_overwritten(self):
        InfoPage.objects.filter(slug="privacy").update(content="Свой текст")
        create_pages(apps, None)
        self.assertEqual(InfoPage.objects.get(slug="privacy").content, "Свой текст")
        self.assertEqual(InfoPage.objects.count(), 2)

    def test_unfilled_text_cannot_be_published(self):
        for slug in ("privacy", "offer"):
            r = self._patch(slug, {"is_published": True})
            self.assertEqual((r.status_code, list(r.data)), (400, ["content"]))
        r = self._patch(
            "privacy", {"content": "ООО «Пример», сервер в Ташкенте", "is_published": True}
        )
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(self.client.get("/api/pages/privacy/").status_code, 200)
        # a published page cannot be turned back into an unfilled one
        self.assertEqual(self._patch("privacy", {"content": "[ИНН]"}).status_code, 400)

    def test_sample_marks_cannot_be_published_either(self):
        r = self._patch("privacy", {"content": "ООО (ЗАПОЛНИТЬ: название)", "is_published": True})
        self.assertEqual((r.status_code, list(r.data)), (400, ["content"]))

    def test_address_is_fixed_because_every_form_links_to_it(self):
        for slug in ("policy", ""):
            r = self._patch("privacy", {"slug": slug})
            self.assertEqual((r.status_code, list(r.data)), (400, ["slug"]), slug)
        self.assertEqual(self._patch("privacy", {"slug": "privacy", "order": 5}).status_code, 200)

    def test_draft_can_be_saved_half_filled_and_other_pages_are_free(self):
        self.assertEqual(self._patch("privacy", {"content": "ООО [ИНН]"}).status_code, 200)
        r = self.admin.post(
            "/api/admin/pages/", {"title": "Оплата", "content": "[Click]"}, format="json"
        )
        self.assertEqual(r.status_code, 201)
