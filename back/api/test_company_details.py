"""Legal details of the seller: shown in the footer, edited in the admin settings."""

from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework.test import APIClient

from .models import ContactInfo

DETAILS = {"company_name": "ООО «Пример»", "tax_id": "123456789", "legal_address": "г. Ташкент"}


class CompanyDetailsTest(TestCase):
    def test_empty_database_gives_empty_strings(self):
        r = self.client.get("/api/contact/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual({k: r.json()[k] for k in DETAILS}, dict.fromkeys(DETAILS, ""))

    def test_staff_edits_visitors_see(self):
        ContactInfo.objects.create(phone="1", email="a@a.uz", address="x")
        admin = APIClient()
        admin.force_authenticate(
            User.objects.create_user("staff", password="pw-staff-123", is_staff=True)
        )
        r = admin.patch("/api/admin/contact/", DETAILS, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual({k: self.client.get("/api/contact/").json()[k] for k in DETAILS}, DETAILS)
