"""Search engines must get a separate title and description for every page."""

import tempfile
from pathlib import Path

from django.test import TestCase, override_settings

from api.models import Brand, Category, InfoPage, NewsItem, Product

INDEX = "<html><head><title>Future Stars</title></head><body><div id=app></div></body></html>"


class SeoTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="IP-камеры", slug="ip-kamery")
        cls.brand = Brand.objects.create(name="Lumera", slug="lumera")
        cls.product = Product.objects.create(
            name='Камера <b>"4 Мп"</b>',
            slug="kamera-4mp",
            description="Уличная камера.\nПитание PoE.",
            category=cls.category,
            brand=cls.brand,
            price=450000,
            manufacturer_sku="LM-4",
        )
        NewsItem.objects.create(title="Склад", slug="sklad", content="x", preview="Открыли склад")
        NewsItem.objects.create(
            title="Черновик", slug="draft", content="x", preview="y", is_published=False
        )
        InfoPage.objects.create(title="Гарантия", slug="garantiya", content="Срок в талоне")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        Path(tmp.name, "index.html").write_text(INDEX, encoding="utf-8")
        override = override_settings(
            FRONTEND_DIR=tmp.name, ALLOWED_HOSTS=["10.0.0.5", "example.uz"], DEBUG=False
        )
        override.enable()
        self.addCleanup(override.disable)

    def page(self, path, status=200):
        response = self.client.get(path, HTTP_HOST="example.uz")
        self.assertEqual(response.status_code, status, path)
        return response.content.decode()

    def test_every_page_has_its_own_title(self):
        paths = ["/", "/catalog", "/catalog/ip-kamery", "/product/kamera-4mp", "/brands"]
        paths += ["/brands/lumera", "/promo", "/news", "/news/sklad", "/about", "/contact"]
        paths += ["/info/garantiya"]
        titles = {self.page(p).split("<title>")[1].split("</title>")[0] for p in paths}
        self.assertEqual(len(titles), len(paths))
        for path in paths:
            self.assertIn('<meta name="description" content="', self.page(path))
            self.assertNotIn("noindex", self.page(path))

    def test_product_page(self):
        html = self.page("/product/kamera-4mp")
        self.assertIn("450 000 сум", html)
        self.assertIn("LM-4", html)
        self.assertIn('<link rel="canonical" href="https://example.uz/product/kamera-4mp">', html)
        self.assertNotIn("<b>", html)  # names from the admin panel are escaped

    def test_address_is_the_domain_even_if_the_proxy_hides_it(self):
        response = self.client.get("/catalog", HTTP_HOST="10.0.0.5")
        self.assertContains(response, 'href="https://example.uz/catalog"')

    def test_canonical_ignores_filters(self):
        html = self.page("/catalog/ip-kamery?sort=price&page=2")
        self.assertIn('href="https://example.uz/catalog/ip-kamery"', html)

    def test_service_pages_are_not_indexed(self):
        for path in ("/cart", "/favorites", "/compare", "/admin/login", "/catalog?q=abc"):
            self.assertIn('content="noindex"', self.page(path))

    def test_missing_pages_answer_404(self):
        for path in ("/product/none", "/catalog/none", "/brands/none", "/news/draft", "/nope/x"):
            self.assertIn("noindex", self.page(path, status=404))

    def test_api_gives_the_same_texts_to_the_site(self):
        data = self.client.get("/api/seo/?path=/catalog/ip-kamery", HTTP_HOST="example.uz").json()
        self.assertIn(f"<title>{data['title']}</title>", self.page("/catalog/ip-kamery"))

    def test_sitemap_and_robots(self):
        xml = self.page("/sitemap.xml")
        for path in ("/", "/product/kamera-4mp", "/catalog/ip-kamery", "/brands/lumera"):
            self.assertIn(f"<loc>https://example.uz{path}</loc>", xml)
        self.assertNotIn("draft", xml)
        self.assertNotIn("/cart", xml)
        robots = self.page("/robots.txt")
        self.assertIn("Sitemap: https://example.uz/sitemap.xml", robots)
        self.assertNotIn("Disallow: /api", robots)  # Google reads the catalog through it
