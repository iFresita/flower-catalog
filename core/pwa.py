"""Public install metadata and app icons, independent of private dashboard data."""
import base64
import hashlib
import io
import re

from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from PIL import Image, ImageDraw, ImageOps

from .domain import DEFAULTS, ROOT
from .models import Workspace

ICON_SIZES = (180, 192, 512)
MAX_IMAGE_BYTES = 3 * 1024 * 1024
MAX_IMAGE_PIXELS = 16_777_216
MEDIA_KEY = re.compile(r"/media/([a-f0-9]{64}\.(?:jpg|png|webp))")
DATA_IMAGE = re.compile(r"data:image/(?:jpeg|png|webp);base64,([A-Za-z0-9+/=]+)")


def public_brand():
    cfg = Workspace.objects.filter(pk=1).values_list("settings", flat=True).first() or DEFAULTS
    # Only public branding is used. No product, client or order data enters the manifest.
    result = {}
    for key in ("businessName", "logo", "favicon", "primary", "background"):
        value = cfg.get(key, DEFAULTS[key])
        result[key] = value if isinstance(value, str) else DEFAULTS[key]
    result["businessName"] = result["businessName"].strip() or "Mi florería"
    for key in ("primary", "background"):
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", result[key]):
            result[key] = DEFAULTS[key]
    return result


@never_cache
@require_safe
def manifest(request):
    brand = public_brand()
    name = brand["businessName"]
    revision = hashlib.sha256(
        (brand["favicon"] + "|" + brand["logo"] + "|" + brand["primary"]).encode("utf-8")
    ).hexdigest()[:16]
    return JsonResponse({
        "id": "/",
        "name": name,
        "short_name": name[:24],
        "description": "Catálogo digital de " + name,
        "lang": "es-PE",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "background_color": brand["background"],
        "theme_color": brand["primary"],
        "prefer_related_applications": False,
        "icons": [
            {"src": f"/pwa/icon/{size}.png?v={revision}", "sizes": f"{size}x{size}",
             "type": "image/png", "purpose": "any"}
            for size in (192, 512)
        ]
    }, content_type="application/manifest+json", json_dumps_params={"ensure_ascii": False})


def configured_image(request, value):
    """Read only the existing validated inline or same-origin media references."""
    if not value or len(value) > 4 * 1024 * 1024 + 100:
        return None
    match = DATA_IMAGE.fullmatch(value)
    if match:
        raw = base64.b64decode(match.group(1), validate=True)
    else:
        match = MEDIA_KEY.fullmatch(value)
        if not match:
            return None
        # Uses the existing MySQL/Cellar media reader; never fetches arbitrary URLs.
        from .views import media
        response = media(request, match.group(1))
        raw = response.content
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        return None
    with Image.open(io.BytesIO(raw)) as source:
        if source.format not in ("PNG", "JPEG", "WEBP") or source.width * source.height > MAX_IMAGE_PIXELS:
            return None
        return ImageOps.exif_transpose(source).convert("RGBA")


def default_icon(size, color):
    # Neutral, original flower mark only when no valid configured image exists.
    out = Image.new("RGBA", (size, size), color)
    draw = ImageDraw.Draw(out)
    cx = cy = size / 2
    for x, y in ((0, -.17), (.16, -.06), (.10, .15), (-.10, .15), (-.16, -.06)):
        r = size * .12
        px, py = cx + x * size, cy + y * size
        draw.ellipse((px-r, py-r, px+r, py+r), fill="white")
    r = size * .078
    draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill=color)
    return out


def icon_png(size, source, color):
    if source is None:
        out = default_icon(size, color)
    else:
        # Square opaque canvas with safe padding, without stretching or cropping the logo.
        out = Image.new("RGBA", (size, size), "white")
        edge = round(size * .80)
        source = source.copy()
        scale = min(edge / source.width, edge / source.height)
        new_size = (max(1, round(source.width * scale)), max(1, round(source.height * scale)))
        source = source.resize(new_size, Image.Resampling.LANCZOS)
        out.alpha_composite(source, ((size-source.width)//2, (size-source.height)//2))
    data = io.BytesIO()
    out.convert("RGB").save(data, format="PNG", optimize=True)
    return data.getvalue()


@require_safe
def icon(request, size):
    if size not in ICON_SIZES:
        raise Http404
    brand = public_brand()
    source = None
    for value in (brand["favicon"], brand["logo"]):
        try:
            source = configured_image(request, value)
        except (Http404, ValueError, OSError, SyntaxError, Image.DecompressionBombError):
            source = None
        if source is not None:
            break
    response = HttpResponse(icon_png(size, source, brand["primary"]), content_type="image/png")
    response["Cache-Control"] = "public, max-age=0, must-revalidate"
    return response


@never_cache
@require_safe
def service_worker(request):
    response = HttpResponse((ROOT / "static" / "pwa-sw.js").read_text(encoding="utf-8"),
                            content_type="application/javascript")
    response["Service-Worker-Allowed"] = "/"
    return response
