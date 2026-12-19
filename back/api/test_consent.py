"""Public forms need the visitor's consent, and the consent is recorded (law 547, art. 21)."""

from django.contrib.auth.models import User
from django.core.cache import caches
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Category, ContactMessage, Order, Product, ProductQuestion, ProductReview


class ConsentTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name="Cameras", slug="cameras")
        cls.product = Product.objects.create(
            name="Cam", slug="cam", category=cat, description="d", price=10
        )
        cls.staff = User.objects.create_user("staff", password="pw-staff-123", is_staff=True)

    def setUp(self):
        for c in caches.all(initialized_only=False):
            c.clear()
        self.api = APIClient()

    def forms(self):
        order = {
            "customer_name": "A",
            "customer_phone": "+998901234567",
            "items": [{"product": self.product.id, "quantity": 1}],
        }
        return [
            ("/api/orders/", order, Order),
            (
                "/api/contact/message/",
                {"name": "A", "email": "a@a.uz", "message": "hi"},
                ContactMessage,
            ),
            (
                "/api/products/cam/reviews/",
                {"author_name": "A", "rating": 5, "text": "ok"},
                ProductReview,
            ),
            ("/api/products/cam/questions/", {"author_name": "A", "text": "ok"}, ProductQuestion),
        ]

    def test_without_consent_is_400_and_nothing_saved(self):
        for url, body, model in self.forms():
            for extra in ({}, {"consent": False}, {"consent": None}):
                with self.subTest(url=url, extra=extra):
                    r = self.api.post(url, {**body, **extra}, format="json")
                    self.assertEqual((r.status_code, list(r.data)), (400, ["consent"]))
                    self.assertEqual(
                        str(r.data["consent"][0]),
                        "Отметьте согласие на обработку персональных данных.",
                    )
                    self.assertEqual(model.objects.count(), 0)

    def test_consent_is_recorded(self):
        for url, body, model in self.forms():
            with self.subTest(url=url):
                r = self.api.post(url, {**body, "consent": True}, format="json")
                self.assertEqual(r.status_code, 201, r.data)
                self.assertNotIn("consent", r.data)
                row = model.objects.get()
                self.assertIsNotNone(row.consent_at)
                self.assertEqual(row.consent_version, "2026-12-19")

    def test_client_cannot_set_the_record_itself(self):
        url, body, _ = self.forms()[0]
        fake = {"consent_at": "2000-01-01T00:00:00Z", "consent_version": "x"}
        self.api.post(url, {**body, **fake, "consent": True}, format="json")
        order = Order.objects.get()
        self.assertEqual(order.consent_version, "2026-12-19")
        self.assertGreater(order.consent_at.year, 2000)

    def test_old_order_without_consent_can_change_status(self):
        order = Order.objects.create(customer_name="A", customer_phone="1")
        self.api.force_authenticate(self.staff)
        r = self.api.patch(f"/api/orders/{order.id}/", {"status": "processing"}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        order.refresh_from_db()
        self.assertIsNone(order.consent_at)

    def test_staff_sees_when_consent_was_given(self):
        url, body, _ = self.forms()[0]
        self.api.post(url, {**body, "consent": True}, format="json")
        self.api.post(self.forms()[1][0], {**self.forms()[1][1], "consent": True}, format="json")
        self.api.force_authenticate(self.staff)
        for admin_url in ("/api/orders/", "/api/admin/messages/"):
            self.assertIsNotNone(self.api.get(admin_url).data["results"][0]["consent_at"])
