"""Titles and descriptions for search engines, sitemap.xml and robots.txt.

The site is a Vue application: without this every address would return the same
<title>. The texts live only here: index.html gets them from config.views.spa_index,
and the site asks /api/seo/?path=... when a visitor moves between pages."""

import re
from dataclasses import dataclass
from html import escape
from urllib.parse import quote

from django.conf import settings

from api.models import Brand, Category, InfoPage, NewsItem, Product

SITE = "Future Stars"


@dataclass(frozen=True)
class Page:
    title: str
    description: str = ""
    index: bool = True
    status: int = 200
    image: str = ""


PAGES = {
    "/": Page(
        f"Камеры видеонаблюдения и сетевое оборудование в Узбекистане | {SITE}",
        "IP-камеры, видеорегистраторы, PoE-коммутаторы, точки Wi-Fi, контроль доступа и ИБП. "
        "Цены в сумах, заявка на сайте, подбор по схеме объекта.",
    ),
    "/catalog": Page(
        f"Каталог: видеонаблюдение, сети, контроль доступа | {SITE}",
        "Разделы каталога с ценами в сумах. Фильтры по цене, бренду, наличию и характеристикам.",
    ),
    "/promo": Page(
        f"Акции и скидки на видеонаблюдение и сетевое оборудование | {SITE}",
        "Товары со сниженной ценой: старая и новая цена в сумах, размер скидки, наличие.",
    ),
    "/brands": Page(
        f"Бренды камер и сетевого оборудования в каталоге | {SITE}",
        "Список производителей. Выберите бренд, чтобы посмотреть его товары, цены и наличие.",
    ),
    "/news": Page(f"Новости магазина {SITE}", f"Новости и объявления {SITE}."),
    "/about": Page(
        f"О компании {SITE}",
        f"Чем занимается {SITE}: видеонаблюдение, сетевое оборудование, контроль доступа.",
    ),
    "/contact": Page(
        f"Контакты: телефон, адрес, режим работы | {SITE}",
        "Напишите или позвоните, чтобы подобрать камеры и оборудование для своего объекта.",
    ),
    "/cart": Page(f"Корзина | {SITE}", index=False),
    "/favorites": Page(f"Избранное | {SITE}", index=False),
    "/compare": Page(f"Сравнение товаров | {SITE}", index=False),
}
NOT_FOUND = Page(f"Страница не найдена | {SITE}", index=False, status=404)


def shorten(text: str, limit: int = 160) -> str:
    """One line of plain text cut at a word boundary."""
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rsplit(" ", 1)[0].rstrip(",.;:") + "…"


def product_page(slug: str) -> Page | None:
    product = (
        Product.objects.select_related("brand").prefetch_related("images").filter(slug=slug).first()
    )
    if not product:
        return None
    facts = []
    if product.price:
        facts.append(f"Цена {product.price:,.0f} сум".replace(",", " "))
    else:
        facts.append("Цена по запросу")
    if product.manufacturer_sku:
        facts.append(f"артикул {product.manufacturer_sku}")
    images = sorted(product.images.all(), key=lambda image: not image.is_main)
    title = f"{product.name}: цена и характеристики"
    return Page(
        f"{title} | {SITE}" if len(title) < 60 else title,
        shorten(f"{', '.join(facts)}. {product.description}"),
        image=images[0].image.url if images and images[0].image else "",
    )


def category_page(slug: str) -> Page | None:
    category = Category.objects.filter(slug=slug).first()
    return category and Page(
        f"{category.name}: цены в Узбекистане | {SITE}",
        f"{category.name} в каталоге {SITE}. Цены в сумах, характеристики, наличие. "
        "Модели можно сравнить и заказать на сайте.",
    )


def brand_page(slug: str) -> Page | None:
    brand = Brand.objects.filter(slug=slug).first()
    return brand and Page(
        f"{brand.name}: товары и цены | {SITE}",
        shorten(brand.description)
        or f"Товары {brand.name} в каталоге {SITE}: цены в сумах, характеристики, наличие.",
    )


def news_page(slug: str) -> Page | None:
    item = NewsItem.objects.filter(slug=slug, is_published=True).first()
    return item and Page(f"{item.title} | {SITE}", shorten(item.preview))


def info_page(slug: str) -> Page | None:
    page = InfoPage.objects.filter(slug=slug, is_published=True).first()
    return page and Page(f"{page.title} | {SITE}", shorten(page.content))


SECTIONS = {
    "product": product_page,
    "catalog": category_page,
    "brands": brand_page,
    "news": news_page,
    "info": info_page,
}


def page_for(path: str, search: bool = False) -> Page:
    path = path.rstrip("/") or "/"
    if search and path == "/catalog":
        return Page(f"Поиск по каталогу | {SITE}", index=False)
    if path in PAGES:
        return PAGES[path]
    if path == "/admin" or path.startswith("/admin/"):
        return Page(f"Админ-панель | {SITE}", index=False)
    parts = path.strip("/").split("/")
    if len(parts) == 2 and parts[0] in SECTIONS:
        return SECTIONS[parts[0]](parts[1]) or NOT_FOUND
    return NOT_FOUND


def base_url(request) -> str:
    """Public address of the site. The proxy may pass neither the protocol nor the domain,
    so in production it is https and the first domain from ALLOWED_HOSTS."""
    if settings.DEBUG:
        return f"http://{request.get_host()}"
    domain = next(
        (h for h in settings.ALLOWED_HOSTS if re.fullmatch(r"[\w-]+(\.[\w-]+)*\.[a-z]{2,}", h)), ""
    )
    return f"https://{domain or request.get_host()}"


def head_tags(request, page: Page) -> str:
    base = base_url(request)
    path = quote(request.path.rstrip("/") or "/")
    tags = [f"<title>{escape(page.title)}</title>"]
    if page.description:
        tags.append(f'<meta name="description" content="{escape(page.description)}">')
    if not page.index:
        return "\n    ".join([*tags, '<meta name="robots" content="noindex">'])
    image = page.image or "/future_stars.png"
    tags += [
        f'<link rel="canonical" href="{escape(base + path)}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{SITE}">',
        f'<meta property="og:title" content="{escape(page.title)}">',
        f'<meta property="og:description" content="{escape(page.description)}">',
        f'<meta property="og:url" content="{escape(base + path)}">',
        f'<meta property="og:image" content="{escape(image if "://" in image else base + image)}">',
    ]
    return "\n    ".join(tags)


def sitemap(base: str) -> str:
    rows = [(path, None) for path, page in PAGES.items() if page.index]
    for prefix, queryset, date in (
        ("catalog", Category.objects.order_by("id"), "updated_at"),
        ("brands", Brand.objects.order_by("id"), None),
        ("product", Product.objects.order_by("id"), "updated_at"),
        ("news", NewsItem.objects.filter(is_published=True).order_by("id"), None),
        ("info", InfoPage.objects.filter(is_published=True).order_by("id"), "updated_at"),
    ):
        for row in queryset.values("slug", *([date] if date else [])):
            rows.append((f"/{prefix}/{quote(row['slug'])}", row[date] if date else None))
    urls = "".join(
        f"<url><loc>{escape(base + path)}</loc>"
        + (f"<lastmod>{changed:%Y-%m-%d}</lastmod>" if changed else "")
        + "</url>\n"
        for path, changed in rows
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n"
    )


def robots(base: str) -> str:
    return f"User-agent: *\nDisallow: /admin\n\nSitemap: {base}/sitemap.xml\n"
