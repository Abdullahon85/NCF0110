"""Single-container mode: the built Vue site is served by Django itself."""

from pathlib import Path

from django.conf import settings
from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.http import require_safe

from config import seo


@require_safe
def spa_index(request):
    """index.html of the Vue site for every route that is not the API, media or static.

    Files that exist in the build (/assets/..., favicon) are sent earlier by WhiteNoise.
    404 when FRONTEND_DIR is not set (local development: the site runs on Vite)."""
    if not settings.FRONTEND_DIR:
        raise Http404
    try:
        html = (Path(settings.FRONTEND_DIR) / "index.html").read_text(encoding="utf-8")
    except FileNotFoundError:
        raise Http404 from None
    page = seo.page_for(request.path, search="q" in request.GET)
    html = html.replace("<title>Future Stars</title>", seo.head_tags(request, page), 1)
    response = HttpResponse(html, content_type="text/html; charset=utf-8", status=page.status)
    response["Cache-Control"] = "no-cache"  # always pick up a new build after a redeploy
    return response


@require_safe
def seo_meta(request):
    """Title and description of a page for the browser tab when the visitor moves inside the site."""
    page = seo.page_for(request.GET.get("path", "/")[:300], search="q" in request.GET)
    return JsonResponse({"title": page.title, "description": page.description})


@require_safe
def sitemap_xml(request):
    return HttpResponse(seo.sitemap(seo.base_url(request)), content_type="application/xml")


@require_safe
def robots_txt(request):
    return HttpResponse(seo.robots(seo.base_url(request)), content_type="text/plain; charset=utf-8")
