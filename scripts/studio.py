#!/usr/bin/env python3
"""Site Studio engine: design history, similarity checks, linting, render QA.

Pure standard library. Optional: Pillow (visual fingerprints), Playwright (render QA).

  studio.py history  [--json] [--last N]
  studio.py check    spec.json [--threshold 0.55]
  studio.py lint     site.html
  studio.py render   site.html
  studio.py record   site.html [--threshold 0.55]
  studio.py rebuild  DIR

History file: $SITE_STUDIO_HISTORY or ./design-history.json (override with --history PATH).
"""
import argparse, colorsys, datetime, difflib, glob, html, json, math, os, re, sys
from collections import Counter

DEFAULT_THRESHOLD = 0.55
META_RE = re.compile(r'<script[^>]*id=["\']design-metadata["\'][^>]*>(.*?)</script>', re.S | re.I)

# ----------------------------------------------------------------------------- history io

def history_path(args):
    return args.history or os.environ.get("SITE_STUDIO_HISTORY") or "design-history.json"

def load_history(path):
    if not os.path.exists(path):
        return {"schema": "site-studio-history/1", "sites": []}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("sites", [])
    return data

def save_history(path, data):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)

def extract_metadata(html_text):
    m = META_RE.search(html_text)
    if not m:
        raise ValueError("no <script type=\"application/json\" id=\"design-metadata\"> block found")
    return json.loads(m.group(1))

def normalize_spec(obj):
    """Accept full metadata, {concept, design}, or a bare design object."""
    if "design" in obj:
        return obj
    return {"design": obj, "concept": obj.get("concept", {})}

# ----------------------------------------------------------------------------- similarity

def _norm(v):
    return str(v).strip().lower() if v not in (None, "") else None

def _set(v):
    if v is None:
        return set()
    if isinstance(v, str):
        v = [v]
    return {_norm(x) for x in v if _norm(x)}

def _jaccard(a, b):
    if not a and not b:
        return None
    return len(a & b) / len(a | b)

def _hex_to_lab(h):
    h = str(h).lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        return None
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    x = (lin[0] * .4124 + lin[1] * .3576 + lin[2] * .1805) / .95047
    y = (lin[0] * .2126 + lin[1] * .7152 + lin[2] * .0722)
    z = (lin[0] * .0193 + lin[1] * .1192 + lin[2] * .9505) / 1.08883
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))

def _de(a, b):
    return math.dist(a, b)

def _palette_sim(ca, cb):
    if not ca or not cb:
        return None
    ga, gb = _hex_to_lab(ca.get("ground", "")), _hex_to_lab(cb.get("ground", ""))
    aa = [x for x in (_hex_to_lab(c) for c in [ca.get("ink", "")] + list(ca.get("accents", []))) if x]
    ab = [x for x in (_hex_to_lab(c) for c in [cb.get("ink", "")] + list(cb.get("accents", []))) if x]
    parts = []
    if ga and gb:
        parts.append(max(0.0, 1 - _de(ga, gb) / 40))
    if aa and ab:
        nearest = [min(_de(x, y) for y in ab) for x in aa]
        parts.append(max(0.0, 1 - (sum(nearest) / len(nearest)) / 45))
    return sum(parts) / len(parts) if parts else None

def _fonts(t):
    t = t or {}
    return {_norm(re.split(r"[,]", str(t.get(k, "")))[0].strip("'\" ")) for k in ("display", "text") if t.get(k)}

AXES = [  # (label, weight, function(a_design, b_design, a_meta, b_meta) -> sim or None)
    ("layout_structure", 3.0, lambda a, b, *_: _cat(a.get("layout_structure"), b.get("layout_structure"))),
    ("hero", 2.5, lambda a, b, *_: _cat(a.get("hero"), b.get("hero"))),
    ("navigation", 2.0, lambda a, b, *_: _cat(a.get("navigation"), b.get("navigation"))),
    ("type_families", 2.5, lambda a, b, *_: _jaccard(_fonts(a.get("type")), _fonts(b.get("type")))),
    ("type_classification", 2.0, lambda a, b, *_: _jaccard(_set((a.get("type") or {}).get("classification")),
                                                         _set((b.get("type") or {}).get("classification")))),
    ("color_strategy", 2.0, lambda a, b, *_: _cat((a.get("color") or {}).get("strategy"), (b.get("color") or {}).get("strategy"))),
    ("palette", 2.0, lambda a, b, *_: _palette_sim(a.get("color"), b.get("color"))),
    ("stance", 2.0, lambda a, b, ma, mb: _cat((ma.get("concept") or {}).get("stance"), (mb.get("concept") or {}).get("stance"))),
    ("grid", 1.5, lambda a, b, *_: _cat(a.get("grid"), b.get("grid"))),
    ("interaction_model", 1.5, lambda a, b, *_: _jaccard(_set(a.get("interaction_model")), _set(b.get("interaction_model")))),
    ("imagery", 1.0, lambda a, b, *_: _jaccard(_set(a.get("imagery")), _set(b.get("imagery")))),
    ("shape", 1.0, lambda a, b, *_: _shape(a.get("shape"), b.get("shape"))),
    ("motion", 1.0, lambda a, b, *_: _jaccard(_set(a.get("motion")), _set(b.get("motion")))),
    ("density", 0.5, lambda a, b, *_: _cat(a.get("density"), b.get("density"))),
    ("sections", 1.5, lambda a, b, *_: _seq(a.get("sections"), b.get("sections"))),
]

def _cat(x, y):
    x, y = _norm(x), _norm(y)
    if x is None or y is None:
        return None
    return 1.0 if x == y else 0.0

def _shape(a, b):
    if not a or not b:
        return None
    vals = [_cat(a.get(k), b.get(k)) for k in ("radius", "borders", "shadows")]
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None

def _seq(a, b):
    if not a or not b:
        return None
    # compare generic section roles, so "hero-poster" vs "poster-hero" still count
    return difflib.SequenceMatcher(None, [_norm(x) for x in a], [_norm(x) for x in b]).ratio()

def similarity(ma, mb):
    a, b = ma.get("design") or {}, mb.get("design") or {}
    total = wsum = 0.0
    shared = []
    for label, w, fn in AXES:
        s = fn(a, b, ma, mb)
        if s is None:
            continue
        total += w * s
        wsum += w
        if s >= 0.75:
            shared.append(label)
    return (total / wsum if wsum else 0.0), shared

def compare_to_history(meta, sites, skip_id=None):
    rows = []
    for s in sites:
        if skip_id and s.get("id") == skip_id:
            continue
        sim, shared = similarity(meta, s)
        rows.append((sim, s, shared))
    rows.sort(key=lambda r: -r[0])
    return rows

def _label(s):
    p = s.get("project") or {}
    c = s.get("concept") or {}
    return f'{s.get("id", "?")} · {p.get("name", "?")} · "{c.get("name", "?")}"'

# ----------------------------------------------------------------------------- history cmd

def axis_values(site):
    d = site.get("design") or {}
    t = d.get("type") or {}
    c = d.get("color") or {}
    out = {
        "layout_structure": _set(d.get("layout_structure")),
        "hero": _set(d.get("hero")),
        "navigation": _set(d.get("navigation")),
        "grid": _set(d.get("grid")),
        "stance": _set((site.get("concept") or {}).get("stance")),
        "type_classification": _set(t.get("classification")),
        "font_family": _fonts(t),
        "color_strategy": _set(c.get("strategy")),
        "radius": _set((d.get("shape") or {}).get("radius")),
        "shadows": _set((d.get("shape") or {}).get("shadows")),
        "imagery": _set(d.get("imagery")),
        "motion": _set(d.get("motion")),
        "interaction_model": _set(d.get("interaction_model")),
        "density": _set(d.get("density")),
    }
    return out

def cmd_history(args):
    data = load_history(history_path(args))
    sites = data["sites"]
    n = len(sites)
    if n == 0:
        msg = {"sites": 0, "avoid": [], "note": "Empty history: every direction is open. Still avoid anti-patterns.md."}
        print(json.dumps(msg, indent=2) if args.json else "History is empty: every direction is open. Still avoid references/anti-patterns.md.")
        return 0
    counters = {}
    for s in sites:
        for k, vals in axis_values(s).items():
            counters.setdefault(k, Counter()).update(vals)
    recent = sites[-args.last:]
    recent_vals = {}
    for s in recent[-3:]:
        for k, vals in axis_values(s).items():
            recent_vals.setdefault(k, set()).update(vals)

    avoid = []
    for k, c in counters.items():
        for v, cnt in c.items():
            share = cnt / n
            reason = None
            if k == "font_family":
                reason = f"font used in {cnt} site(s)"  # never reuse a family casually
            elif n >= 4 and share >= 0.25:
                reason = f"used in {cnt}/{n} sites ({share:.0%})"
            elif k in ("layout_structure", "hero", "navigation", "stance", "color_strategy") and v in recent_vals.get(k, ()):
                reason = "used in one of the last 3 sites"
            if reason:
                avoid.append({"axis": k, "value": v, "reason": reason})
    palettes = [((s.get("design") or {}).get("color") or {}) for s in recent]
    moves = [m for s in recent for m in ((s.get("concept") or {}).get("signature_moves") or [])]
    report = {
        "sites": n,
        "frequencies": {k: dict(c.most_common()) for k, c in counters.items()},
        "avoid": avoid,
        "recent": [_label(s) for s in recent],
        "recent_palettes": [{"ground": p.get("ground"), "ink": p.get("ink"), "accents": p.get("accents")} for p in palettes],
        "recent_signature_moves": moves,
        "recent_material_worlds": [(s.get("concept") or {}).get("material_world") for s in recent],
    }
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    print(f"DESIGN HISTORY: {n} site(s)  [{history_path(args)}]\n")
    print("Recent:")
    for r in report["recent"]:
        print("  -", r)
    print("\nFrequencies (axis: value×count):")
    for k, c in counters.items():
        print(f"  {k:20s} " + ", ".join(f"{v}×{cnt}" for v, cnt in c.most_common(8)))
    print("\nRecent palettes (avoid landing near these):")
    for p in report["recent_palettes"]:
        print(f"  ground {p['ground']}  ink {p['ink']}  accents {p['accents']}")
    print("\nRecent signature moves (do not reuse the idea):")
    for m in moves:
        print("  -", m)
    print("\nAVOID LIST (hard constraint unless justified in concept.history_exceptions):")
    for a in avoid:
        print(f"  ✗ {a['axis']} = {a['value']}  ({a['reason']})")
    return 0

# ----------------------------------------------------------------------------- check cmd

def cmd_check(args):
    with open(args.spec, encoding="utf-8") as f:
        meta = normalize_spec(json.load(f))
    sites = load_history(history_path(args))["sites"]
    return report_similarity(meta, sites, args.threshold)

def report_similarity(meta, sites, threshold, skip_id=None):
    if not sites:
        print("No history yet: similarity 0.00 (PASS)")
        return 0
    rows = compare_to_history(meta, sites, skip_id)
    if not rows:
        print("No other sites in history (PASS)")
        return 0
    top = rows[0]
    verdict = "PASS" if top[0] < threshold else "TOO SIMILAR"
    print(f"Max similarity {top[0]:.2f} vs {_label(top[1])}  → {verdict} (threshold {threshold})")
    print(f"  shared axes: {', '.join(top[2]) or 'none'}")
    for sim, s, shared in rows[1:4]:
        print(f"  {sim:.2f}  {_label(s)}  shared: {', '.join(shared) or 'none'}")
    if verdict != "PASS":
        print("  → Change the shared axes (start with the highest-weight ones) or pick another concept.")
    return 0 if verdict == "PASS" else 2

# ----------------------------------------------------------------------------- lint cmd

CLICHES = ["elevate your", "unlock ", "discover the", "experience the", "seamless", "crafted with passion",
           "your journey", "look no further", "fast-paced world", "revolutioniz", "unleash", "designed for you",
           "to the next level", "where quality meets", "perfect blend", "lorem ipsum", "game-changer",
           "elevate every", "curated just for you", "redefin", "embark on"]
DEFAULT_FONTS = ["inter", "poppins", "montserrat", "roboto", "open sans", "lato", "nunito", "raleway", "playfair display"]
REQUIRED = [("concept", "name"), ("concept", "thesis"), ("concept", "signature_moves"), ("design", "layout_structure"),
            ("design", "hero"), ("design", "navigation"), ("design", "type"), ("design", "color"), ("project", "niche")]

def visible_text(src):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", src, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return html.unescape(re.sub(r"\s+", " ", t))

def _is_purple(hexv):
    lab = _hex_to_lab(hexv)
    if not lab:
        return False
    h = hexv.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    return 0.66 <= hue <= 0.85 and sat > 0.35 and 0.25 < light < 0.8

def lint(src):
    issues = []  # (level, id, message)
    add = lambda lvl, i, m: issues.append((lvl, i, m))
    meta = None
    try:
        meta = extract_metadata(src)
        for a, b in REQUIRED:
            if not (meta.get(a) or {}).get(b):
                add("ERROR", "metadata-missing", f"design-metadata missing {a}.{b}")
        if len((meta.get("concept") or {}).get("signature_moves") or []) < 2:
            add("WARN", "few-signature-moves", "fewer than 2 signature moves declared")
    except Exception as e:
        add("ERROR", "metadata", f"design-metadata invalid: {e}")
    if not re.match(r"\s*<!doctype html", src, re.I):
        add("ERROR", "doctype", "missing <!doctype html>")
    if not re.search(r'<meta[^>]+name=["\']viewport', src, re.I):
        add("ERROR", "viewport", "missing viewport meta")
    if not re.search(r"<html[^>]+lang=", src, re.I):
        add("WARN", "lang", "<html> has no lang attribute")
    # self-containment
    for m in re.finditer(r'<script[^>]+src=["\'](https?:)?//', src, re.I):
        add("ERROR", "external-script", "external <script src> breaks self-containment")
    for m in re.finditer(r'<link[^>]+href=["\']((?:https?:)?//[^"\']+)', src, re.I):
        url = m.group(1)
        if "fonts.googleapis.com" in url or "fonts.gstatic.com" in url:
            add("WARN", "google-fonts", "Google Fonts link: network dependency (OK unless strict offline is required)")
        else:
            add("ERROR", "external-link", f"external resource {url[:80]}")
    for m in re.finditer(r'(?:src|srcset|poster)=["\']((?:https?:)?//[^"\']+)', src, re.I):
        if "<script" not in src[max(0, m.start() - 30):m.start()]:
            add("ERROR", "external-media", f"external media {m.group(1)[:80]}")
    for m in re.finditer(r'url\(\s*["\']?((?:https?:)?//[^)"\']+)', src, re.I):
        if "fonts.gstatic.com" not in m.group(1):
            add("ERROR", "external-css-url", f"external url() {m.group(1)[:80]}")
    # a11y basics
    imgs_no_alt = [m for m in re.finditer(r"<img(?![^>]*\balt=)[^>]*>", src, re.I)]
    if imgs_no_alt:
        add("WARN", "img-alt", f"{len(imgs_no_alt)} <img> without alt")
    if ":focus-visible" not in src and ":focus" not in src:
        add("WARN", "focus", "no :focus / :focus-visible styles")
    if re.search(r"(animation|transition)\s*:", src) and "prefers-reduced-motion" not in src:
        add("WARN", "reduced-motion", "animations present but no prefers-reduced-motion handling")
    # AI-default tells
    css = " ".join(re.findall(r"<style[^>]*>(.*?)</style>", src, re.S | re.I)) + " " + " ".join(re.findall(r'style="([^"]*)"', src))
    for fam in re.findall(r"font-family\s*:\s*([^;}\n]+)", css, re.I):
        first = fam.split(",")[0].strip().strip("'\"").lower()
        if first in DEFAULT_FONTS:
            add("WARN", "default-font", f"default AI font as primary: {first}")
    for g in re.findall(r"(?:linear|radial|conic)-gradient\(([^;]+)", css, re.I):
        if any(_is_purple(h) for h in re.findall(r"#[0-9a-fA-F]{3,6}\b", g)):
            add("WARN", "purple-gradient", "indigo/violet gradient (default SaaS look)")
            break
    if re.search(r"backdrop-filter\s*:\s*blur", css, re.I):
        add("WARN", "glassmorphism", "backdrop-filter blur (glassmorphism)")
    if len(re.findall(r"repeat\(\s*3\s*,\s*(?:1fr|minmax)", css, re.I)) >= 1:
        add("WARN", "three-cards", "3-equal-column grid present: check it is not the icon+heading+text card trio")
    radii = re.findall(r"border-radius\s*:\s*(1[2-9]|2[0-4])px", css, re.I)
    shadows = re.findall(r"box-shadow\s*:\s*(?!none)", css, re.I)
    if len(radii) >= 5 and len(shadows) >= 5:
        add("WARN", "rounded-shadow-cards", f"{len(radii)} radii 12–24px + {len(shadows)} shadows: uniform soft-card look")
    if re.search(r":hover[^{]*\{[^}]*translateY\(\s*-\s*[2-8]px", css, re.I):
        add("WARN", "hover-lift", "hover lift on cards (generic)")
    text = visible_text(src)
    low = text.lower()
    for c in CLICHES:
        if c in low:
            add("ERROR" if c == "lorem ipsum" else "WARN", "cliche", f'cliché copy: "{c.strip()}"')
    if "★★★★★" in text:
        add("WARN", "five-stars", "five-star testimonial pattern")
    emoji = re.findall(r"[\U0001F300-\U0001FAFF✨]", text)
    if len(emoji) > 4:
        add("WARN", "emoji-icons", f"{len(emoji)} emoji in visible text (emoji-as-icons look)")
    # accepted warnings
    accepted = set(((meta or {}).get("qa") or {}).get("lint_warnings_accepted") or [])
    issues = [("ACCEPTED" if lvl == "WARN" and i in accepted else lvl, i, m) for lvl, i, m in issues]
    return issues, meta

def cmd_lint(args):
    with open(args.html, encoding="utf-8") as f:
        src = f.read()
    issues, _ = lint(src)
    kb = len(src.encode()) / 1024
    print(f"LINT {args.html}  ({kb:.0f} KB)")
    if not issues:
        print("  ✓ clean")
    seen = set()
    for lvl, i, m in issues:
        if (lvl, m) in seen:
            continue
        seen.add((lvl, m))
        print(f"  {lvl:8s} [{i}] {m}")
    errors = sum(1 for l, *_ in issues if l == "ERROR")
    warns = sum(1 for l, *_ in issues if l == "WARN")
    print(f"  → {errors} error(s), {warns} warning(s)")
    return 1 if errors else 0

# ----------------------------------------------------------------------------- render + fingerprint

def qa_dir(html_path):
    d = os.path.join(os.path.dirname(os.path.abspath(html_path)), "_qa")
    os.makedirs(d, exist_ok=True)
    return d

def fingerprint(png_path):
    try:
        from PIL import Image
    except ImportError:
        return None
    px = lambda img: list(img.get_flattened_data() if hasattr(img, "get_flattened_data") else img.getdata())
    im = Image.open(png_path).convert("RGB")
    gray = im.convert("L").resize((32, 20))
    small = im.resize((64, 40)).quantize(colors=6).convert("RGB")
    hist = Counter(px(small))
    tot = sum(hist.values())
    colors = [{"rgb": list(c), "share": round(n / tot, 3)} for c, n in hist.most_common(6)]
    return {"layout": px(gray), "colors": colors}

def visual_similarity(fa, fb):
    if not fa or not fb:
        return None
    a, b = fa["layout"], fb["layout"]
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    num = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    den = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)) or 1
    corr = max(0.0, num / den)
    # color overlap: for each color in A, nearest in B within threshold, weighted by share
    overlap = 0.0
    for ca in fa["colors"]:
        best = min(fb["colors"], key=lambda cb: math.dist(ca["rgb"], cb["rgb"]))
        if math.dist(ca["rgb"], best["rgb"]) < 40:
            overlap += min(ca["share"], best["share"])
    return 0.5 * corr + 0.5 * min(1.0, overlap)

RENDER_JS = """() => {
  const vw = window.innerWidth;
  const small = [...document.querySelectorAll('a,button,input,select,textarea,[role=button]')].filter(e => {
    const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && (r.height < 40 || r.width < 40);
  }).length;
  const offenders = [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > vw + 1)
     .slice(0, 5).map(e => e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : ''));
  const fam = s => getComputedStyle(document.querySelector(s) || document.body).fontFamily;
  return {
    overflowX: document.documentElement.scrollWidth > vw + 1,
    overflowOffenders: offenders,
    pageHeight: document.documentElement.scrollHeight,
    smallTapTargets: small,
    fonts: { h1: fam('h1'), body: fam('body'), button: fam('button') },
    loadedFaces: [...document.fonts].filter(f => f.status === 'loaded').map(f => f.family),
    headings: [...document.querySelectorAll('h1,h2')].slice(0, 12).map(h => h.textContent.trim().slice(0, 60)),
  };
}"""

def cmd_render(args):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright not installed. To enable render QA:\n"
              "  pip install playwright && python -m playwright install chromium\n"
              "If that is impossible here, review the code manually against the 7 QA questions in SKILL.md.")
        return 3
    out = qa_dir(args.html)
    url = "file://" + os.path.abspath(args.html)
    report = {}
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, vp, mobile in (("desktop", {"width": 1440, "height": 900}, False),
                                 ("mobile", {"width": 390, "height": 844}, True)):
            ctx = browser.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile)
            page = ctx.new_page()
            errors, external = [], []
            page.on("console", lambda m, e=errors: e.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda exc, e=errors: e.append(str(exc)))
            page.on("request", lambda r, x=external: x.append(r.url) if not r.url.startswith(("file:", "data:", "blob:", "about:")) else None)
            page.goto(url, wait_until="networkidle")
            page.wait_for_timeout(600)
            page.screenshot(path=os.path.join(out, f"{name}-fold.png"))
            page.screenshot(path=os.path.join(out, f"{name}-full.png"), full_page=True)
            info = page.evaluate(RENDER_JS)
            info["consoleErrors"] = errors
            info["externalRequests"] = sorted(set(external))
            report[name] = info
            ctx.close()
        browser.close()
    print(f"RENDER → screenshots in {out}/  (desktop-fold, desktop-full, mobile-fold, mobile-full)")
    problems = 0
    for name, info in report.items():
        print(f"\n[{name}] height {info['pageHeight']}px · fonts h1={info['fonts']['h1'][:50]} | body={info['fonts']['body'][:50]}")
        if info["consoleErrors"]:
            problems += 1
            print(f"  ✗ console errors: {info['consoleErrors'][:5]}")
        if info["overflowX"]:
            problems += 1
            print(f"  ✗ horizontal overflow; offenders: {info['overflowOffenders']}")
        if name == "mobile" and info["smallTapTargets"] > 3:
            print(f"  ! {info['smallTapTargets']} tap targets under 40px")
        if info["externalRequests"]:
            print(f"  ! external requests: {info['externalRequests'][:5]}")
        print(f"  headings: {info['headings']}")
    with open(os.path.join(out, "render-report.json"), "w") as f:
        json.dump(report, f, indent=2)
    fp = fingerprint(os.path.join(out, "desktop-fold.png"))
    if fp:
        sites = load_history(history_path(args))["sites"]
        own_id = None
        try:
            own_id = extract_metadata(open(args.html, encoding="utf-8").read()).get("id")
        except Exception:
            pass
        sims = sorted(((visual_similarity(fp, s.get("_fingerprint")), s) for s in sites
                       if s.get("_fingerprint") and s.get("id") != own_id), key=lambda r: -(r[0] or 0))
        if sims:
            v, s = sims[0]
            flag = "  ✗ looks too close: rethink composition/palette" if v >= 0.7 else ""
            print(f"\nVisual similarity (above-fold, heuristic) nearest: {v:.2f} vs {_label(s)}{flag}")
    print("\nNow LOOK at the screenshots and answer the 7 critique questions in SKILL.md.")
    return 1 if problems else 0

# ----------------------------------------------------------------------------- record / rebuild

def record_file(path, data, threshold, quiet=False):
    with open(path, encoding="utf-8") as f:
        src = f.read()
    issues, meta = lint(src)
    if meta is None:
        raise ValueError(f"{path}: no valid design-metadata")
    errs = [m for l, _, m in issues if l == "ERROR"]
    if errs and not quiet:
        print(f"  ! recording despite lint errors: {errs[:3]}")
    meta.setdefault("id", os.path.splitext(os.path.basename(os.path.dirname(os.path.abspath(path))))[0])
    meta.setdefault("created", datetime.date.today().isoformat())
    fold = os.path.join(os.path.dirname(os.path.abspath(path)), "_qa", "desktop-fold.png")
    if os.path.exists(fold):
        fp = fingerprint(fold)
        if fp:
            meta["_fingerprint"] = fp
    meta["_file"] = os.path.abspath(path)
    meta["_recorded"] = datetime.datetime.now().isoformat(timespec="seconds")
    if not quiet:
        report_similarity(meta, data["sites"], threshold, skip_id=meta["id"])
    data["sites"] = [s for s in data["sites"] if s.get("id") != meta["id"]] + [meta]
    return meta

def cmd_record(args):
    hp = history_path(args)
    data = load_history(hp)
    meta = record_file(args.html, data, args.threshold)
    save_history(hp, data)
    print(f"Recorded {_label(meta)} → {hp} ({len(data['sites'])} site(s))")
    return 0

def cmd_rebuild(args):
    hp = history_path(args)
    data = load_history(hp)
    found = []
    for p in glob.glob(os.path.join(args.dir, "**", "*.html"), recursive=True):
        try:
            src = open(p, encoding="utf-8").read()
            found.append((extract_metadata(src).get("created", ""), p))
        except Exception:
            continue
    for _, p in sorted(found):
        record_file(p, data, DEFAULT_THRESHOLD, quiet=True)
    save_history(hp, data)
    print(f"Rebuilt history from {len(found)} file(s) → {hp} ({len(data['sites'])} site(s))")
    return 0

# ----------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--history", help="path to design-history.json")
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("history"); h.add_argument("--json", action="store_true"); h.add_argument("--last", type=int, default=8)
    c = sub.add_parser("check"); c.add_argument("spec"); c.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    l = sub.add_parser("lint"); l.add_argument("html")
    r = sub.add_parser("render"); r.add_argument("html")
    rc = sub.add_parser("record"); rc.add_argument("html"); rc.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD)
    rb = sub.add_parser("rebuild"); rb.add_argument("dir")
    # allow --history after the subcommand too
    for p in (h, c, l, r, rc, rb):
        p.add_argument("--history", dest="history_sub")
    args = ap.parse_args()
    args.history = getattr(args, "history_sub", None) or args.history
    return {"history": cmd_history, "check": cmd_check, "lint": cmd_lint, "render": cmd_render,
            "record": cmd_record, "rebuild": cmd_rebuild}[args.cmd](args)

if __name__ == "__main__":
    sys.exit(main())
