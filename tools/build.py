#!/usr/bin/env python3
"""IdeaPack static site generator.

Reads src/data/*.json (content taken from the current ideapack.com.ua) and
writes plain HTML pages into the repository root, keeping the original URL
slugs (/bumazhnye-pakety/, /pro-nas/ …) so existing links and SEO survive.

    python3 tools/build.py
"""
import json, re, html, hashlib, os, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
DATA = SRC / "data"
SITE_URL = "https://ideapack.com.ua"
ASSET_V = datetime.date.today().strftime("%Y%m%d")

CATALOG = json.loads((DATA / "catalog.json").read_text("utf-8"))
CATTEXT = json.loads((DATA / "cattext.json").read_text("utf-8"))
GLYPHS = (SRC / "glyphs.svg").read_text("utf-8")
LOGO_SVG = (SRC / "logo.svg").read_text("utf-8")

PHONE1, PHONE1_T = "+380937010117", "093 701 01 17"
PHONE2, PHONE2_T = "+380967010117", "096 701 01 17"
EMAIL = "idea.pack.odessa@gmail.com"
ADDRESS = "м. Одеса, просп. Князя Володимира Великого, 82-А"
ADDRESS_NOTE = "колишній просп. Добровольського"
HOURS = "Пн–Пт, 9:00–18:00"
INSTAGRAM = "https://www.instagram.com/ideapack_odesa/"
VIBER1 = "viber://chat?number=%2B380937010117"
VIBER2 = "viber://chat?number=%2B380967010117"
MAPS = "https://www.google.com/maps/search/?api=1&query=" + "Одеса, проспект Князя Володимира Великого 82А".replace(" ", "+")

esc = lambda s: html.escape(str(s), quote=True)

# ---------------------------------------------------------------------------
# Catalog structure (mirrors the original menu)
# ---------------------------------------------------------------------------
GROUPS = [
    ("bumazhnye-pakety", "Паперові пакети", "bag", ["laminovani-pakety", "pakety-z-dyzainerskoho-kartonu", "pakety-z-kraft-kartonu"]),
    ("pakety-kraft", "Крафтові пакети", "kraft", ["kraft-pakety-z-ruchkamy", "kraft-pakety-bez-ruchok"]),
    ("polietilenovi-paketi", "Поліетиленові пакети", "banan", ["pakety-banan", "pakety-petlia", "pakety-maika"]),
    ("pakuvannia-dlia-posylok", "Пакування для посилок", "mailer", ["kurierski-polietylenovi-pakety", "polipropilenovi-paketi", "paketi-z-bigunkom", "golografichni-paketi"]),
    ("korobky", "Коробки", "lid", ["kartonni-korobky", "korobky-dlia-tsukerok", "korobky-dlia-bizhuterii-yuvelirnykh-prykras", "korobki-z-mikrogofrokartonu", "korobki-z-drukom"]),
    ("konverti", "Конверти", "env", []),
    ("lozhementy", "Ложементи", "foam", ["lozhementy-z-kartonu", "lozhementy-z-porolonu"]),
    ("atlasni-strichky-ta-shnurky", "Стрічки", "ribbon", ["atlasni-strichky", "repsovi-strichky"]),
    ("papir-dlia-pakuvannia", "Папір для пакування", "tissue", ["papir-tishiu"]),
    ("napovnuvach", "Наповнювач", "filler", ["dereviana-struzhka", "paperovyi-napovniuvach"]),
    ("polihrafichna-produktsiia", "Поліграфічна продукція", "sticker", ["bloknoty", "stikery", "lystivky", "birky"]),
]
GROUP_SHORT = {
    "bumazhnye-pakety": "Ламіновані, з дизайнерського та крафт-картону",
    "pakety-kraft": "З крученими ручками та без ручок, білий і бурий крафт",
    "polietilenovi-paketi": "«Банан», «петля», «майка» — з друком і без",
    "pakuvannia-dlia-posylok": "Кур'єрські, поліпропіленові, з бігунком, голографічні",
    "korobky": "Для цукерок, біжутерії, з мікрогофрокартону, з друком",
    "konverti": "Кольорові конверти С6, С5, А5 та крафтові",
    "lozhementy": "Картонні та поролонові вставки для фіксації",
    "atlasni-strichky-ta-shnurky": "Атласні та репсові стрічки",
    "papir-dlia-pakuvannia": "Папір тіш'ю різних кольорів",
    "napovnuvach": "Дерев'яна стружка та паперовий наповнювач",
    "polihrafichna-produktsiia": "Стікери, блокноти, листівки, бірки",
}
SUB_NAME = {}
SUB_GLYPH = {
    "laminovani-pakety": "bag", "pakety-z-dyzainerskoho-kartonu": "bag", "pakety-z-kraft-kartonu": "bag",
    "kraft-pakety-z-ruchkamy": "kraft", "kraft-pakety-bez-ruchok": "sack",
    "pakety-banan": "banan", "pakety-petlia": "loop", "pakety-maika": "maika",
    "kurierski-polietylenovi-pakety": "mailer", "polipropilenovi-paketi": "pp", "paketi-z-bigunkom": "zip", "golografichni-paketi": "holo",
    "kartonni-korobky": "lid", "korobky-dlia-tsukerok": "penal", "korobky-dlia-bizhuterii-yuvelirnykh-prykras": "boxbag",
    "korobki-z-mikrogofrokartonu": "mbox", "korobki-z-drukom": "lid", "konverti": "env",
    "lozhementy-z-kartonu": "foam", "lozhementy-z-porolonu": "foam", "atlasni-strichky": "ribbon", "repsovi-strichky": "ribbon",
    "papir-tishiu": "tissue", "dereviana-struzhka": "wood", "paperovyi-napovniuvach": "filler",
    "bloknoty": "note", "stikery": "sticker", "lystivky": "card", "birky": "tag",
}
SUB_DEFAULT_COLOR = {
    "pakety-z-dyzainerskoho-kartonu": "#1c1f22", "pakety-z-kraft-kartonu": "#b88a5a", "kurierski-polietylenovi-pakety": "#d9dcdf",
    "lozhementy-z-kartonu": "#c9a57a", "lozhementy-z-porolonu": "#3a3d40", "paperovyi-napovniuvach": "#c9a57a", "dereviana-struzhka": "#d9b47c",
    "stikery": "#67b437", "kartonni-korobky": "#f1efe8", "korobky-dlia-tsukerok": "#f1efe8",
    "korobky-dlia-bizhuterii-yuvelirnykh-prykras": "#f1efe8", "korobki-z-drukom": "#f4efe4",
}
for slug, info in CATALOG.items():
    SUB_NAME[slug] = info["h1"]
for g in GROUPS:
    SUB_NAME.setdefault(g[0], g[1])

COLORS = [  # order matters: specific before generic
    ("небесно-блакит", "#8ec9f0"), ("темно-зелен", "#24543a"), ("світло-зелен", "#b5e0a0"), ("темно-синій", "#1d2b53"),
    ("пудрова троянда", "#d9a6a0"), ("біло-бур", "#efe9dd|#b88a5a"), ("буро-бур", "#b88a5a"), ("прозорий матовий", "rgba(236,242,245,.82)"),
    ("матовий", "rgba(236,242,245,.82)"), ("прозор", "rgba(255,255,255,.42)"), ("фісташк", "#c3d89a"), ("бірюз", "#3fb8b0"),
    ("лілов", "#b48cc8"), ("фіолет", "#6d4ba0"), ("сапфір", "#1f4e9e"), ("бордов", "#7a1e2b"), ("марсал", "#8a3b3e"),
    ("корал", "#f07b66"), ("персик", "#f6c39f"), ("пудров", "#e9c4be"), ("золот", "#cfa94c"), ("графіт", "#3b3f44"),
    ("бузков", "#c7b3e0"), ("м'ятн", "#a8dcc8"), ("блакит", "#9ccbe8"), ("рожев", "#f2b8c6"), ("червон", "#d8343b"),
    ("жовт", "#f2d24b"), ("зелен", "#4e9a47"), ("синій", "#24479b"), ("сір", "#a3a7ab"), ("бежев", "#e9dcc6"),
    ("чорн", "#1c1f22"), ("бурий", "#b88a5a"), ("коричнев", "#9b6b43"), ("крафтов", "#c9a57a"), ("крафт", "#b88a5a"), ("біл", "#f7f6f1"),
]

def color_for(name, sub):
    n = name.lower()
    for key, c in COLORS:
        if key in n:
            return c
    return SUB_DEFAULT_COLOR.get(sub, "#f1efe8")

def bg_for(color):
    if color.startswith("rgba"):
        return "#d8e3e8"
    c = color.split("|")[0].lstrip("#")
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    lum = (0.299 * r + 0.587 * g + 0.114 * b)
    return "#e4e2da" if lum > 225 else "#efeee8"

def glyph_for(name, sub):
    n = name.lower()
    if "пенал" in n: return "penal"
    if "кришка+дно" in n or "кришка" in n: return "lid"
    if "коробка-сумка" in n: return "boxbag"
    if "цільнокроєн" in n: return "mbox"
    if "з бігунком" in n: return "zip"
    if "голографіч" in n: return "holo"
    if "без ручок" in n: return "sack"
    if "з ручкою" in n and sub == "kurierski-polietylenovi-pakety": return "mailer"
    return SUB_GLYPH.get(sub, "lid")

def pattern_for(name):
    n = name.lower()
    if "merry christmas" in n: return "xmas"
    if "україна сильна" in n or "made in ukraine" in n: return "ua"
    if "пташка" in n: return "bird"
    if any(k in n for k in ("принт", "польові квіти", "піони", "крокуси")): return "flor"
    return None

def glyph_svg(g, color, cls="", label="", pat=None):
    c1, _, c2 = color.partition("|")
    style = f"--c:{c1};" + (f"--c2:{c2};" if c2 else "") + (f"--pat:url(#{pat});" if pat else "")
    if c1.startswith("rgba"):
        style += "--ln:rgba(20,40,50,.35);"
    if g in ("bag",) and c1 in ("#1c1f22", "#3b3f44", "#1d2b53", "#24479b", "#7a1e2b", "#1f4e9e", "#6d4ba0", "#24543a", "#8a3b3e"):
        style += "--h:#d7d7d2;"
    aria = f' role="img" aria-label="{esc(label)}"' if label else ' aria-hidden="true"'
    return f'<svg class="{cls}" viewBox="0 0 160 160" style="{style}"{aria}><use href="#g-{g}"/></svg>'

DIM_RE = re.compile(r"(?:[СCАA]\d\+?\s*)?\(?\d+(?:[,.]\d+)?(?:\s*[хx×]\s*\d+(?:[,.]\d+)?)+(?:\s*\+\s*\d+\s*кл)?(?:\s*мм|\s*см)?\)?(?:\s*\(зовнішній[^)]*\))?(?:\s*\(А\d\+?\))?")
PACK_RE = re.compile(r"\(\s*уп\.?\s*(\d+)\s*шт\.?\s*\)", re.I)

def split_name(name, sub):
    pack = None
    m = PACK_RE.search(name)
    if m:
        pack = int(m.group(1)); name = PACK_RE.sub("", name)
    name = re.sub(r"\s+", " ", name).strip().replace("пакетз", "пакет з")
    m = DIM_RE.search(name)
    if m and re.search(r"\d\s*[хx×]\s*\d", m.group(0)):
        size = m.group(0).strip()
        rest = (name[:m.start()] + " " + name[m.end():]).strip(" ,")
        size = re.sub(r"\s*[хx]\s*", "×", size)
        size = re.sub(r"^([СCАA]\d\+?)\s*\(([^)]*)\)", r"\1 · \2", size)
        size = size.replace("(зовнішній", " · зовн.").replace("×", "×")
        size = re.sub(r"\s*\(А(\d\+?)\)", r" · А\1", size)
        size = size.replace("(", "").replace(")", "").strip()
        rest = re.sub(r"\s+", " ", rest)
        rest = re.sub(r'"([^"]+)"', r"«\1»", rest)
        rest = rest[:1].upper() + rest[1:] if rest else SUB_NAME.get(sub, "")
        return size, rest, pack
    return name, SUB_NAME.get(sub, ""), pack

def fmt_price(p):
    if p is None: return ""
    s = f"{p:.2f}".rstrip("0").rstrip(".")
    return s.replace(".", ",")

def products_for(sub):
    """Merge identical product names (colour variants without names) into one card."""
    info = CATALOG.get(sub)
    if not info: return []
    merged = {}
    order = []
    for it in info["items"]:
        key = it["name"]
        if key not in merged:
            merged[key] = dict(name=key, prices=[], labels=set(), old=None, variants=0)
            order.append(key)
        m = merged[key]
        m["variants"] += 1
        if it["price"] is not None: m["prices"].append(it["price"])
        for l in it["labels"]:
            if not l.startswith("−") and l != "коробки з друком": m["labels"].add(l)
            if l.startswith("−"): m["sale"] = l
        if it.get("old"): m["old"] = it["old"]
    out = []
    for key in order:
        m = merged[key]
        size, rest, pack = split_name(key, sub)
        color = color_for(key, sub)
        g = glyph_for(key, sub)
        pid = hashlib.md5((sub + "|" + key).encode()).hexdigest()[:10]
        pmin = min(m["prices"]) if m["prices"] else None
        pmax = max(m["prices"]) if m["prices"] else None
        out.append(dict(id=pid, sub=sub, name=key, pat=pattern_for(key), size=size, rest=rest, pack=pack, color=color, glyph=g,
                        pmin=pmin, pmax=pmax, variants=m["variants"], labels=sorted(m["labels"]), old=m["old"], sale=m.get("sale")))
    return out

def group_products(gslug, subs):
    seen, out = set(), []
    for s in (subs or [gslug]):
        for p in products_for(s):
            k = p["name"]
            if k in seen: continue
            seen.add(k); out.append(p)
    return out

def min_price(prods):
    ps = [p["pmin"] for p in prods if p["pmin"] is not None and not p["pack"]]
    return min(ps) if ps else None

# ---------------------------------------------------------------------------
# Icons
# ---------------------------------------------------------------------------
ICONS = {
    "phone": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/>',
    "viber": '<path d="M12 3c4.8 0 8.5 2.4 8.5 7.3 0 4.6-3.2 7.2-8 7.2-.9 0-1.7-.1-2.4-.2L7 20v-3.3C4.6 15.6 3.5 13.4 3.5 10.3 3.5 5.4 7.2 3 12 3z"/><path d="M9.3 7.6c.4-.3.9-.2 1.1.2l.6 1.2c.2.4.1.8-.2 1.1l-.4.3c.4 1 1.2 1.8 2.2 2.2l.3-.4c.3-.3.7-.4 1.1-.2l1.2.6c.4.2.5.7.2 1.1-.6.9-1.6 1.2-2.6.7a7.4 7.4 0 0 1-4-4c-.4-1 0-2.1.5-2.8z"/>',
    "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/>',
    "pin": '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "list": '<path d="M9 4h6a1 1 0 0 1 1 1v1H8V5a1 1 0 0 1 1-1z"/><path d="M16 5h2a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h2"/><path d="M9 11h6M9 15h4"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
    "x": '<path d="M6 6l12 12M18 6 6 18"/>',
    "chev": '<path d="m6 9 6 6 6-6"/>',
    "ig": '<rect x="3.5" y="3.5" width="17" height="17" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.2" cy="6.8" r=".8" fill="currentColor"/>',
    "truck": '<path d="M3 6h11v10H3zM14 9h4l3 3v4h-7"/><circle cx="7" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/>',
    "card": '<rect x="3" y="5.5" width="18" height="13" rx="2"/><path d="M3 10h18M7 15h4"/>',
    "return": '<path d="M9 14 4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',
    "file": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
    "pen": '<path d="m15 5 4 4L8 20H4v-4z"/><path d="m13 7 4 4"/>',
    "eye": '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "print": '<path d="M7 8V3h10v5"/><rect x="3" y="8" width="18" height="9" rx="2"/><path d="M7 14h10v7H7z"/>',
    "box": '<path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z"/><path d="m3 7.5 9 4.5 9-4.5M12 12v9"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 13 9 5 9-5"/>',
    "spark": '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M6 18l2.5-2.5M15.5 8.5 18 6"/>',
    "factory": '<path d="M3 21V10l6 4V10l6 4V5h6v16z"/><path d="M7 17h2M12 17h2M17 17h2"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9.5h8M8 12.5h5"/>',
    "tag": '<path d="M3 12V4h8l10 10-8 8z"/><circle cx="7.5" cy="8.5" r="1.5"/>',
    "shield": '<path d="M12 3 5 6v6c0 4.5 3 7.7 7 9 4-1.3 7-4.5 7-9V6z"/><path d="m9 12 2 2 4-4"/>',
    "brush": '<path d="M18 3 9 12l3 3 9-9z"/><path d="M9 12c-3 0-5 2-5 5 0 1.5-1 2.5-2 3 3 1 8 0 9-3"/>',
    "drop": '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11z"/>',
    "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-6 8-6s8 2 8 6"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.5"/>',
    "minus": '<path d="M5 12h14"/>',
}
def ic(name, cls="i"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'

LOGO_SYMBOL = LOGO_SVG.replace('<svg xmlns="http://www.w3.org/2000/svg"', '<symbol id="logo"').replace("</svg>", "</symbol>")
LOGO_SYMBOL = re.sub(r'\s(role|aria-label)="[^"]*"', "", LOGO_SYMBOL)
LOGO_SYMBOL = re.sub(r"<title>.*?</title>", "", LOGO_SYMBOL)
LOGO_VB = re.search(r'viewBox="([^"]+)"', LOGO_SVG).group(1)
def logo(label=True):
    return f'<svg viewBox="{LOGO_VB}" role="img" aria-label="IdeaPack — запакуй свою ідею"><use href="#logo"/></svg>'

# ---------------------------------------------------------------------------
# Page frame
# ---------------------------------------------------------------------------
def rel(depth):
    return "../" * depth if depth else "./"

def nav_html(p, current):
    mega_cols = []
    cols = [GROUPS[0:3], GROUPS[3:5], GROUPS[5:8], GROUPS[8:11]]
    for col in cols:
        parts = []
        for slug, name, _, subs in col:
            items = "".join(f'<li><a href="{p}{s}/">{esc(SUB_NAME[s])}</a></li>' for s in subs if s not in ("kartonni-korobky",))
            parts.append(f'<div class="mega__col"><h3><a href="{p}{slug}/">{esc(name)}</a></h3>{"<ul>" + items + "</ul>" if items else ""}</div>')
        mega_cols.append(f'<div class="mega__grp">{"".join(parts)}</div>')
    def cur(k): return ' aria-current="page"' if current == k else ""
    return f'''<nav class="nav" aria-label="Головне меню">
  <div class="dd" data-dd>
    <button type="button" aria-expanded="false" aria-controls="mega">Каталог {ic("chev")}</button>
    <div class="mega" id="mega"><div class="wrap mega__in">
      {"".join(mega_cols)}
      <div class="mega__promo"><span class="eyebrow">Брендування</span><h3>Потрібен друк логотипу?</h3><p>Друкуємо на пакетах, коробках і стікерах від&nbsp;100&nbsp;шт. Візуалізація — безкоштовно.</p><a class="btn btn--sm" href="{p}druk-logotypu/">Детальніше {ic("arrow","i arr")}</a></div>
      <div class="mega__all"><a class="link" href="{p}catalog/">Увесь каталог з цінами {ic("arrow")}</a></div>
    </div></div>
  </div>
  <a href="{p}druk-logotypu/"{cur("druk")}>Друк логотипу</a>
  <a href="{p}oplata-i-dostavka/"{cur("oplata")}>Оплата і доставка</a>
  <a href="{p}pro-nas/"{cur("pro")}>Про нас</a>
  <a href="{p}contacts/"{cur("contacts")}>Контакти</a>
</nav>'''

def mnav_html(p):
    groups = "".join(
        f'<li><a href="{p}{slug}/">{esc(name)}</a></li>' for slug, name, _, subs in GROUPS)
    return f'''<div class="mnav" id="mnav" aria-label="Мобільне меню">
  <ul class="mnav__main">
    <li><button type="button" aria-expanded="false" data-acc="mcat">Каталог {ic("chev")}</button>
      <ul class="mnav__sub" id="mcat"><li><a href="{p}catalog/">Увесь каталог</a></li>{groups}</ul></li>
    <li><a href="{p}druk-logotypu/">Друк логотипу</a></li>
    <li><a href="{p}oplata-i-dostavka/">Оплата і доставка</a></li>
    <li><a href="{p}tekhnichni-vymohy/">Вимоги до макетів</a></li>
    <li><a href="{p}pro-nas/">Про нас</a></li>
    <li><a href="{p}contacts/">Контакти</a></li>
  </ul>
  <div class="mnav__contact">
    <a class="tel" href="tel:{PHONE1}">{PHONE1_T}</a>
    <a class="tel" href="tel:{PHONE2}">{PHONE2_T}</a>
    <span class="mute" style="color:var(--ink-mute)">{HOURS}</span>
    <button type="button" class="btn btn--block" data-open="calc">Прорахувати замовлення</button>
    <a class="btn btn--ghost btn--block" href="{VIBER1}">{ic("viber")} Написати у Viber</a>
  </div>
</div>'''

def header(p, current):
    return f'''<a class="skip" href="#main">Перейти до вмісту</a>
<header class="hdr" id="hdr">
  <div class="wrap hdr__in">
    <a class="logo" href="{p}" aria-label="IdeaPack — на головну">{logo()}</a>
    {nav_html(p, current)}
    <div class="hdr__end">
      <a class="hdr__phone" href="tel:{PHONE1}"><b>{PHONE1_T}</b><span>{HOURS}</span></a>
      <button type="button" class="req-btn" data-open-drawer aria-label="Моя заявка">{ic("list")}<span class="req-btn__n" data-req-count>0</span></button>
      <button type="button" class="btn btn--sm hdr__cta" data-open="calc">Прорахувати</button>
      <button type="button" class="burger" aria-label="Меню" aria-expanded="false" aria-controls="mnav"><span></span></button>
    </div>
  </div>
</header>
{mnav_html(p)}'''

def footer(p):
    cats = "".join(f'<li><a href="{p}{slug}/">{esc(name)}</a></li>' for slug, name, _, _ in GROUPS)
    year = datetime.date.today().year
    return f'''<footer class="ftr">
  <div class="wrap">
    <div class="ftr__top">
      <div>
        <a class="logo" href="{p}" aria-label="IdeaPack — на головну">{logo()}</a>
        <p class="ftr__about">Виготовлення та брендування пакування для українського бізнесу. Власний цех друку в Одесі, з травня 2018 року.</p>
        <div class="socials"><a href="{INSTAGRAM}" target="_blank" rel="noopener" aria-label="Instagram IdeaPack">{ic("ig")}</a><a href="{VIBER1}" aria-label="Viber">{ic("viber")}</a><a href="mailto:{EMAIL}" aria-label="Email">{ic("mail")}</a></div>
      </div>
      <div><h2>Каталог</h2><ul>{cats}</ul></div>
      <div><h2>Клієнтам</h2><ul>
        <li><a href="{p}druk-logotypu/">Друк логотипу</a></li>
        <li><a href="{p}catalog/">Каталог з цінами</a></li>
        <li><a href="{p}oplata-i-dostavka/">Оплата і доставка</a></li>
        <li><a href="{p}oplata-i-dostavka/#povernennya">Обмін та повернення</a></li>
        <li><a href="{p}tekhnichni-vymohy/">Технічні вимоги до макетів</a></li>
        <li><a href="{p}pro-nas/">Про нас</a></li>
        <li><a href="{p}contacts/">Контакти</a></li>
      </ul></div>
      <div class="ftr__contacts"><h2>Контакти</h2>
        <a href="tel:{PHONE1}">{PHONE1_T}</a><a href="tel:{PHONE2}">{PHONE2_T}</a>
        <a href="mailto:{EMAIL}" style="font-size:1rem;margin-top:8px">{EMAIL}</a>
        <address>Виробництво: {ADDRESS}<br>({ADDRESS_NOTE})<br>{HOURS}</address>
      </div>
    </div>
    <div class="ftr__bot"><span>© 2018–{year} IdeaPack™ — запакуй свою ідею</span><span><a href="{p}privacypolicy/">Угода користувача</a> · <a href="{p}policy/">Політика конфіденційності</a></span></div>
  </div>
</footer>'''

PRODUCT_TYPES = ["Паперові пакети", "Крафтові пакети", "Поліетиленові пакети", "Пакування для посилок", "Коробки", "Конверти", "Стікери / поліграфія", "Стрічки, тіш'ю, наповнювач", "Ще не знаю — потрібна порада"]

def calc_form(fid, title="Розрахуємо вартість тиражу", sub="Залиште контакти та кілька деталей — менеджер зв'яжеться, уточнить задачу й назве ціну.", preset=None, kind="calc", compact=False):
    opts = "".join(f'<option{" selected" if preset == t else ""}>{esc(t)}</option>' for t in PRODUCT_TYPES)
    return f'''<form class="card-form" data-lead="{kind}" novalidate>
  <h3>{title}</h3><p>{sub}</p>
  <div class="fgrid">
    <div class="field"><label for="{fid}-name">Ім'я</label><input class="inp" id="{fid}-name" name="name" autocomplete="name" required placeholder="Як до вас звертатися"><span class="ferr" aria-live="polite"></span></div>
    <div class="field"><label for="{fid}-phone">Телефон</label><input class="inp" id="{fid}-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" required placeholder="0__ ___ __ __"><span class="ferr" aria-live="polite"></span></div>
    <div class="field full"><label for="{fid}-type">Що потрібно</label><select class="inp" id="{fid}-type" name="product">{opts}</select></div>
    <div class="field full"><span class="lbl" id="{fid}-pl">Друк</span><div class="seg" role="radiogroup" aria-labelledby="{fid}-pl">
      <input type="radio" id="{fid}-p1" name="print" value="З друком логотипу" checked><label for="{fid}-p1">З друком логотипу</label>
      <input type="radio" id="{fid}-p2" name="print" value="Без друку"><label for="{fid}-p2">Без друку</label>
      <input type="radio" id="{fid}-p3" name="print" value="Потрібна порада"><label for="{fid}-p3">Порадьте</label></div></div>
    <div class="field full"><span class="lbl" id="{fid}-ql">Орієнтовний тираж</span><div class="seg" role="radiogroup" aria-labelledby="{fid}-ql">
      <input type="radio" id="{fid}-q1" name="qty" value="до 100 шт"><label for="{fid}-q1">до 100</label>
      <input type="radio" id="{fid}-q2" name="qty" value="100–500 шт" checked><label for="{fid}-q2">100–500</label>
      <input type="radio" id="{fid}-q3" name="qty" value="500–1000 шт"><label for="{fid}-q3">500–1000</label>
      <input type="radio" id="{fid}-q4" name="qty" value="1000+ шт"><label for="{fid}-q4">1000+</label></div></div>
    <div class="field full"><span class="lbl" id="{fid}-cl">Зручний спосіб зв'язку</span><div class="seg" role="radiogroup" aria-labelledby="{fid}-cl">
      <input type="radio" id="{fid}-c1" name="contact" value="Дзвінок" checked><label for="{fid}-c1">Дзвінок</label>
      <input type="radio" id="{fid}-c2" name="contact" value="Viber"><label for="{fid}-c2">Viber</label>
      <input type="radio" id="{fid}-c3" name="contact" value="Email"><label for="{fid}-c3">Email</label></div></div>
    <div class="field full"><label for="{fid}-msg">Коментар <span class="opt">— необов'язково</span></label><textarea class="inp" id="{fid}-msg" name="comment" placeholder="Розмір, колір, кількість кольорів друку, терміни…"></textarea></div>
  </div>
  <input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
  <button class="btn btn--lg btn--block" type="submit" style="margin-top:20px">Отримати розрахунок {ic("arrow","i arr")}</button>
  <p class="consent">Натискаючи кнопку, ви погоджуєтеся з <a href="{{P}}policy/">політикою конфіденційності</a>. Без спаму — лише відповідь на ваш запит.</p>
  {form_ok()}
</form>'''

def form_ok():
    return f'''<div class="form-ok" role="status"><div class="ok-ic">{ic("check")}</div><h3>Дякуємо, заявку отримано!</h3><p>Менеджер зв'яжеться з вами найближчим часом у робочий час ({HOURS}). Якщо питання термінове — телефонуйте: <a href="tel:{PHONE1}">{PHONE1_T}</a>.</p></div>'''

def overlays(p):
    return f'''<div class="drawer" id="drawer" aria-hidden="true">
  <div class="drawer__bg" data-close></div>
  <aside class="drawer__panel" role="dialog" aria-modal="true" aria-labelledby="drawer-t">
    <div class="drawer__head"><h2 id="drawer-t">Моя заявка</h2><button type="button" class="x" data-close aria-label="Закрити">{ic("x")}</button></div>
    <div class="drawer__body">
      <div data-req-empty class="rempty">{ic("list")}<p><b>Заявка поки порожня.</b><br>Додавайте товари з каталогу — менеджер перевірить наявність і підтвердить ціну.</p><a class="btn btn--sm" href="{p}catalog/">До каталогу</a></div>
      <div data-req-full hidden>
        <ul class="ritems" data-req-list></ul>
        <div class="rtotal"><span>Орієнтовно</span><span data-req-total>0 грн</span></div>
        <p class="rnote">Сума попередня: остаточну ціну, наявність і доставку підтвердить менеджер. Оплата — передоплата 70% або 100%.</p>
        <form class="card-form" data-lead="order" novalidate>
          <h3>Надіслати заявку</h3><p>Без реєстрації. Ми передзвонимо й узгодимо деталі.</p>
          <div class="fgrid">
            <div class="field"><label for="d-name">Ім'я</label><input class="inp" id="d-name" name="name" autocomplete="name" required><span class="ferr" aria-live="polite"></span></div>
            <div class="field"><label for="d-phone">Телефон</label><input class="inp" id="d-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" required placeholder="0__ ___ __ __"><span class="ferr" aria-live="polite"></span></div>
            <div class="field full"><span class="lbl" id="d-cl">Зв'язок</span><div class="seg" role="radiogroup" aria-labelledby="d-cl">
              <input type="radio" id="d-c1" name="contact" value="Дзвінок" checked><label for="d-c1">Дзвінок</label>
              <input type="radio" id="d-c2" name="contact" value="Viber"><label for="d-c2">Viber</label></div></div>
            <div class="field full"><label for="d-msg">Коментар <span class="opt">— необов'язково</span></label><textarea class="inp" id="d-msg" name="comment" placeholder="Місто доставки, потрібен друк логотипу…"></textarea></div>
          </div>
          <input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
          <button class="btn btn--lg btn--block" type="submit" style="margin-top:18px">Надіслати заявку {ic("arrow","i arr")}</button>
          <p class="consent">Натискаючи кнопку, ви погоджуєтеся з <a href="{p}policy/">політикою конфіденційності</a>.</p>
          {form_ok()}
        </form>
      </div>
    </div>
  </aside>
</div>
<div class="modal" id="modal-calc" aria-hidden="true">
  <div class="modal__bg" data-close></div>
  <div class="modal__box" role="dialog" aria-modal="true" aria-label="Розрахунок замовлення">
    <button type="button" class="x" data-close aria-label="Закрити">{ic("x")}</button>
    {calc_form("m", sub="Відповімо в робочий час. Візуалізація з вашим логотипом — безкоштовно.").replace("{P}", p)}
  </div>
</div>
<div class="toast" id="toast" role="status" aria-live="polite"><span data-toast-text>Додано до заявки</span><button type="button" data-open-drawer>Переглянути</button></div>
<div class="mbar" id="mbar">
  <a href="tel:{PHONE1}">{ic("phone")} Дзвінок</a>
  <a href="{VIBER1}">{ic("viber")} Viber</a>
  <button type="button" class="go" data-open="calc">Прорахувати</button>
</div>'''

def page(*, path, title, desc, body, current="", depth=None, schema=None, og_image="assets/img/hero-bag-665.jpg", noindex=False, canonical=None):
    depth = path.count("/") if depth is None else depth
    p = rel(depth)
    canon = canonical or (SITE_URL + "/" + path)
    ld = ""
    if schema:
        ld = "\n".join(f'<script type="application/ld+json">{json.dumps(s, ensure_ascii=False)}</script>' for s in schema)
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ""
    doc = f'''<!DOCTYPE html>
<html lang="uk" class="no-js">
<head>
<meta charset="utf-8">
{{BASE}}<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{robots}
<link rel="canonical" href="{canon}">
<meta name="theme-color" content="#0A0F13">
<meta property="og:type" content="website">
<meta property="og:locale" content="uk_UA">
<meta property="og:site_name" content="IdeaPack — запакуй свою ідею">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:image" content="{SITE_URL}/{og_image}">
<link rel="icon" href="{p}assets/img/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{p}assets/img/apple-touch-icon.png">
<link rel="preload" href="{p}assets/fonts/Unbounded-normal-cyrillic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{p}assets/fonts/Nunito-normal-cyrillic.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{p}assets/css/main.css?v={ASSET_V}">
<script>document.documentElement.classList.remove('no-js')</script>
{ld}
</head>
<body>
<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute;width:0;height:0" aria-hidden="true">{LOGO_SYMBOL}</svg>
{GLYPHS}
{header(p, current)}
<main id="main">
{body.replace("{P}", p)}
</main>
{footer(p)}
{overlays(p)}
<script src="{p}assets/js/config.js?v={ASSET_V}"></script>
<script src="{p}assets/js/main.js?v={ASSET_V}" defer></script>
</body>
</html>'''
    out = ROOT / path / "index.html" if path and not path.endswith(".html") else ROOT / (path or "index.html")
    if path == "":
        out = ROOT / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    base = """<script>document.write('<base href="'+(location.hostname.endsWith('github.io')?'/'+location.pathname.split('/')[1]+'/':'/')+'">')</script>""" if path == "404.html" else ""
    doc = doc.replace("{BASE}", base)
    doc = re.sub(r"\n\s*\n", "\n", doc)
    out.write_text(doc, "utf-8")
    PAGES.append(path)

PAGES = []

# ---------------------------------------------------------------------------
# Components
# ---------------------------------------------------------------------------
def product_card(pr, heading="h3"):
    price = fmt_price(pr["pmin"])
    if pr["pmin"] is not None and pr["pmax"] and pr["pmax"] != pr["pmin"]:
        price_html = f'<span class="price"><small>від</small> {price} <small>грн</small></span>'
    else:
        old_html = f'<s>{esc(pr["old"])} грн</s>' if pr["old"] else ""
        unit = " / уп." if pr["pack"] else ""
        price_html = f'<span class="price">{price} <small>грн{unit}</small>{old_html}</span>'
    badges = []
    if pr.get("sale"): badges.append(f'<span class="badge badge--g">{esc(pr["sale"])}</span>')
    for l in pr["labels"]:
        if l == "попереднє замовлення": badges.append('<span class="badge">Під замовлення</span>')
    if pr["variants"] > 1: badges.append(f'<span class="badge badge--w">{pr["variants"]} {"варіанти" if pr["variants"] < 5 else "варіантів"}</span>')
    meta = []
    if pr["pack"]: meta.append(f'уп. {pr["pack"]} шт')
    if "без стрічки" in pr["labels"]: meta.append("без стрічки")
    color = pr["color"]
    data = json.dumps({"id": pr["id"], "t": pr["size"], "d": pr["rest"], "p": pr["pmin"], "u": "уп." if pr["pack"] else "шт", "g": pr["glyph"], "c": color, "bg": bg_for(color), "pt": pr["pat"]}, ensure_ascii=False)
    search = (pr["name"] + " " + pr["rest"] + " " + SUB_NAME.get(pr["sub"], "")).lower()
    return f'''<article class="pc" data-s="{esc(search)}">
  <div class="pc__fig" style="--bg:{bg_for(color)}">{glyph_svg(pr["glyph"], color, pat=pr["pat"])}<div class="pc__badges">{"".join(badges)}</div></div>
  <div class="pc__body">
    <{heading} class="pc__size">{esc(pr["size"])}</{heading}>
    <p class="pc__name">{esc(pr["rest"])}</p>
    {f'<div class="pc__meta">{"".join(f"<span>{esc(m)}</span>" for m in meta)}</div>' if meta else ""}
    <div class="pc__foot">{price_html}<button type="button" class="add" data-add='{esc(data)}' aria-label="Додати до заявки: {esc(pr["size"])} {esc(pr["rest"])}">{ic("plus")}<span>В заявку</span></button></div>
  </div>
</article>'''

def inline_cta(title, text, btn="Прорахувати з друком", kind="calc"):
    return f'''<div class="inline-cta reveal"><div class="inline-cta__ic">{ic("print")}</div><div><h2>{title}</h2><p>{text}</p></div><button type="button" class="btn" data-open="{kind}">{btn} {ic("arrow","i arr")}</button></div>'''

def crumbs(items):
    lis = "".join(f'<li><a href="{u}">{esc(t)}</a></li>' if u else f'<li aria-current="page">{esc(t)}</li>' for t, u in items)
    return f'<nav aria-label="Навігаційний ланцюжок"><ol class="crumbs">{lis}</ol></nav>'

def crumbs_ld(items):
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": t, "item": SITE_URL + "/" + (u or "").replace("{P}", "")} for i, (t, u) in enumerate(items)]}

ORG_LD = {
    "@context": "https://schema.org", "@type": "Organization", "name": "IdeaPack", "url": SITE_URL + "/",
    "logo": SITE_URL + "/assets/img/apple-touch-icon.png", "email": EMAIL, "foundingDate": "2018-05",
    "slogan": "Запакуй свою ідею", "sameAs": [INSTAGRAM],
    "contactPoint": [{"@type": "ContactPoint", "telephone": PHONE1, "contactType": "sales", "areaServed": "UA", "availableLanguage": ["uk"]},
                     {"@type": "ContactPoint", "telephone": PHONE2, "contactType": "sales", "areaServed": "UA"}],
}
LOCAL_LD = {
    "@context": "https://schema.org", "@type": "LocalBusiness", "name": "IdeaPack", "image": SITE_URL + "/assets/img/hero-bag-665.jpg",
    "telephone": PHONE1, "email": EMAIL, "url": SITE_URL + "/",
    "address": {"@type": "PostalAddress", "streetAddress": "просп. Князя Володимира Великого, 82-А", "addressLocality": "Одеса", "addressCountry": "UA"},
    "openingHoursSpecification": [{"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "09:00", "closes": "18:00"}],
}

def seo_text_html(slug):
    t = CATTEXT.get(slug, {}).get("text", "")
    if not t: return ""
    lines = t.split("\n")
    out, ul = [], []
    def flush():
        if ul: out.append("<ul>" + "".join(f"<li>{x}</li>" for x in ul) + "</ul>"); ul.clear()
    for i, l in enumerate(lines):
        if l.startswith("• "):
            body = esc(l[2:])
            body = re.sub(r"^([^:]{3,60}):", r"<strong>\1:</strong>", body)
            ul.append(body); continue
        flush()
        if len(l) < 90 and not l.endswith(".") and (i == 0 or l.endswith("?") or l.endswith(":") is False):
            out.append(f"<h2>{esc(l)}</h2>")
        else:
            out.append(f"<p>{esc(l)}</p>")
    flush()
    return "".join(out)

# ---------------------------------------------------------------------------
# Pages: catalog
# ---------------------------------------------------------------------------
def cat_sidebar(current_group, current_sub, p):
    lis = []
    for slug, name, _, subs in GROUPS:
        n = len(group_products(slug, subs))
        a = ' aria-current="page"' if (slug == current_group and not current_sub) else ""
        sub_html = ""
        if slug == current_group and subs:
            sub_html = "<ul>" + "".join(
                f'<li><a href="{p}{s}/"{" aria-current=\"page\"" if s == current_sub else ""}>{esc(SUB_NAME[s])}</a></li>' for s in subs) + "</ul>"
        lis.append(f'<li><a href="{p}{slug}/"{a}>{esc(name)} <small>{n or "—"}</small></a>{sub_html}</li>')
    return f'''<aside class="cat-side">
  <h2>Категорії</h2><ul class="cat-tree">{"".join(lis)}</ul>
  <div class="side-cta"><b>Потрібен друк вашого логотипу?</b><p>На пакетах, коробках, стікерах — від 100 шт. Візуалізація безкоштовно.</p><button type="button" class="btn btn--sm" data-open="calc">Прорахувати</button></div>
</aside>'''

def products_block(prods, empty_title, empty_text, glyph):
    if not prods:
        return f'''<div class="empty"><div class="glyph">{glyph_svg(glyph, "#c9a57a")}</div><h2>{empty_title}</h2><p>{empty_text}</p>
<div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center"><button type="button" class="btn" data-open="calc">Дізнатися наявність і ціну</button><a class="btn btn--ghost" href="tel:{PHONE1}">{ic("phone")} {PHONE1_T}</a></div></div>'''
    cards = "".join(product_card(x) for x in prods)
    return f'''<div class="toolbar"><label class="search"><span class="sr-only">Пошук у категорії</span>{ic("search")}<input type="search" placeholder="Пошук: розмір, колір, тип…" data-filter></label><span class="count" data-count>{len(prods)} позицій</span></div>
<div class="pgrid" data-grid>{cards}</div><p class="no-res" data-nores>Нічого не знайдено. Спробуйте інший запит або <button type="button" class="link" data-open="calc">запитайте менеджера</button>.</p>'''

def build_category(slug, name, glyph, subs, parent=None):
    """slug: group or subcategory page."""
    is_group = parent is None
    gslug, gname, gglyph, gsubs = parent if parent else (slug, name, glyph, subs)
    depth = 1
    p = rel(depth)
    if is_group:
        prods = group_products(slug, subs)
    elif slug == "kartonni-korobky":
        prods = group_products(slug, ["kartonni-korobky", "korobky-dlia-bizhuterii-yuvelirnykh-prykras"])
    else:
        prods = products_for(slug)
    info = CATTEXT.get(slug, {})
    seo = seo_text_html(slug)
    crumb_items = [("Головна", p), ("Каталог", p + "catalog/")]
    if not is_group:
        crumb_items.append((gname, p + gslug + "/"))
    crumb_items.append((name, None))
    mp = min_price(prods)
    lead = GROUP_SHORT.get(slug) if is_group else f"Розділ «{gname}»."
    if mp is not None:
        lead = lead.rstrip(".") + f". Ціни від {fmt_price(mp)} грн."
    subnav = ""
    if gsubs:
        chips = [f'<a href="{p}{gslug}/"{" aria-current=\"page\"" if is_group else ""}>Усі</a>']
        for s in gsubs:
            n = len(products_for(s)) if s != "kartonni-korobky" else len(group_products(s, ["kartonni-korobky", "korobky-dlia-bizhuterii-yuvelirnykh-prykras"]))
            chips.append(f'<a href="{p}{s}/"{" aria-current=\"page\"" if s == slug else ""}>{esc(SUB_NAME[s])} <small>{n or "під замовл."}</small></a>')
        subnav = f'<nav class="subnav" aria-label="Підкатегорії">{"".join(chips)}</nav>'
    is_print_group = gslug in ("bumazhnye-pakety", "pakety-kraft", "polietilenovi-paketi", "pakuvannia-dlia-posylok", "korobky")
    cta = inline_cta("Хочете таке пакування з вашим логотипом?", "Друкуємо від 100 шт: шовкотрафарет, цифровий друк, ламінація, тиснення, фольгування. Візуалізація — безкоштовно.") if is_print_group else \
          inline_cta("Не знайшли потрібну позицію?", "Каталог показує основний асортимент. Напишіть, що шукаєте, — підберемо варіант або виготовимо під замовлення.", btn="Запитати менеджера")
    body = f'''<section class="phead"><div class="wrap">
  {crumbs(crumb_items)}
  <div class="phead__row"><div><h1>{esc(name)}</h1><p class="lead">{esc(lead)}</p></div>
  <div style="display:flex;gap:10px;flex-wrap:wrap"><button type="button" class="btn" data-open="calc">Прорахувати замовлення</button></div></div>
</div></section>
<section class="sec--tight"><div class="wrap cat-layout">
  {cat_sidebar(gslug, None if is_group else slug, p)}
  <div>
    {subnav}
    {products_block(prods, "Позиції цього розділу — під замовлення", "Актуальний асортимент, кольори й ціни цієї категорії уточнює менеджер. Залиште заявку — відповімо в робочий час.", SUB_GLYPH.get(slug, glyph))}
    {cta}
    {f'<div class="seo"><div class="prose clamp" data-clamp>{seo}</div><button type="button" class="link seo-toggle" data-clamp-btn>Читати повністю {ic("chev")}</button></div>' if seo else ""}
  </div>
</div></section>'''
    title = info.get("title", f"{name} — купити в IdeaPack").replace("купити в інтернет магазині IdeaPack", "купити в Одесі з доставкою по Україні | IdeaPack")
    title = re.sub(r"^(Паперові пакети|Крафтові пакети|Поліетиленові пакети|Пакування для посилок|Коробки|Картонні коробки|Ложементи|Стрічки|Папір для пакування|Наповнювач|Поліграфічна продукція) (?=\S)", "", title) if not is_group else title
    desc = f"{name} від виробника IdeaPack (Одеса). " + (f"Ціни від {fmt_price(mp)} грн. " if mp else "") + "Друк логотипу від 100 шт, гурт і роздріб, доставка Новою Поштою по Україні."
    ld = [crumbs_ld(crumb_items)]
    if prods:
        ld.append({"@context": "https://schema.org", "@type": "ItemList", "name": name, "numberOfItems": len(prods),
                   "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {"@type": "Product", "name": f'{x["size"]} {x["rest"]}'.strip(), "brand": "IdeaPack",
                       "offers": {"@type": "Offer", "priceCurrency": "UAH", "price": x["pmin"], "availability": "https://schema.org/InStock"}}} for i, x in enumerate(prods[:30]) if x["pmin"] is not None]})
    page(path=f"{slug}/", title=title, desc=desc, body=body, schema=ld)

def build_catalog_index():
    p = rel(1)
    tiles = []
    allprods = []
    for slug, name, glyph, subs in GROUPS:
        prods = group_products(slug, subs)
        allprods += prods
        mp = min_price(prods)
        color = {"bag": "#1c1f22", "kraft": "#b88a5a", "banan": "rgba(255,255,255,.42)", "mailer": "#d9dcdf", "lid": "#f1efe8", "env": "#4e9a47",
                 "foam": "#3a3d40", "ribbon": "#d8343b", "tissue": "#a8dcc8", "filler": "#c9a57a", "sticker": "#67b437"}.get(glyph, "#f1efe8")
        tiles.append(f'<a class="gt" href="{p}{slug}/"><span class="gt__fig" style="--bg:{bg_for(color)}">{glyph_svg(glyph, color)}</span><span><b>{esc(name)}</b><span>{esc(GROUP_SHORT[slug])}{f" · від {fmt_price(mp)} грн" if mp else ""}</span></span></a>')
    # dedupe all
    seen, uniq = set(), []
    for x in allprods:
        if x["name"] + x["sub"] in seen: continue
        seen.add(x["name"] + x["sub"]); uniq.append(x)
    body = f'''<section class="phead"><div class="wrap">
  {crumbs([("Головна", p), ("Каталог", None)])}
  <div class="phead__row"><div><h1>Каталог пакування</h1><p class="lead">Пакети, коробки, конверти, стрічки, папір тіш'ю та поліграфія — гуртом і вроздріб. Додайте позиції в заявку: менеджер підтвердить наявність і ціну.</p></div>
  <button type="button" class="btn" data-open="calc">Прорахувати з друком</button></div>
</div></section>
<section class="sec--tight"><div class="wrap">
  <h2 class="sr-only">Категорії</h2>
  <div class="group-tiles">{"".join(tiles)}</div>
  {inline_cta("Пакування з вашим логотипом — від 100 шт", "Будь-яку позицію з каталогу можна брендувати. Допоможемо з макетом і зробимо візуалізацію безкоштовно.")}
  <div style="margin-top:clamp(40px,5vw,72px)">
    <h2 class="h2" style="font-size:clamp(1.5rem,1.1rem + 1.4vw,2.2rem);margin-bottom:22px">Усі позиції з цінами</h2>
    {products_block(uniq, "", "", "lid")}
  </div>
</div></section>'''
    page(path="catalog/", title="Каталог пакування з цінами — пакети, коробки, конверти | IdeaPack",
         desc="Каталог пакування IdeaPack: паперові, крафтові та поліетиленові пакети, коробки, конверти, стрічки, тіш'ю. Ціни, гурт і роздріб, друк логотипу від 100 шт.",
         body=body, schema=[crumbs_ld([("Головна", ""), ("Каталог", "catalog/")])])

# ---------------------------------------------------------------------------
# Shared sections
# ---------------------------------------------------------------------------
FAQ = [
    ("Який мінімальний тираж з друком логотипу?", "<p>Друкуємо на пакетах від <strong>100 шт</strong>. Коробки для цукерок можна замовити й мінімальними тиражами від 50–100 шт — для сезонних колекцій чи тестів. Точний мінімум залежить від виду пакування, тож назвемо його під час розрахунку.</p>"),
    ("У мене немає готового макета. Допоможете?", "<p>Так. У команді є дизайнер: доопрацюємо логотип, допоможемо скласти технічне завдання й адаптуємо макет під друк. <strong>Візуалізацію майбутнього продукту з друком робимо безкоштовно.</strong></p><p>Якщо макет уже є — ось <a href=\"{P}tekhnichni-vymohy/\">технічні вимоги до файлів</a>.</p>"),
    ("Які види друку та обробки ви виконуєте?", "<p>Шовкотрафаретний і цифровий друк, на поліетилені — також флексодрук (в 1, 2 й більше кольорів). Післядрукарська обробка: ламінація (глянцева або матова soft-touch), тиснення, фольгування, УФ-лак.</p>"),
    ("Як відбувається оплата?", "<p>Працюємо за передоплатою <strong>70%</strong> або повною передоплатою. Оплату при отриманні на пошті (накладений платіж) не приймаємо.</p>"),
    ("Як можна отримати замовлення?", "<ul><li>Самовивіз з виробництва в Одесі — пн–пт, 9:00–18:00 (крім святкових днів).</li><li>По Одесі — безкоштовна доставка від суми замовлення 5000 грн (Новою Поштою за попередньою домовленістю). Кур'єр службами таксі — за рахунок замовника.</li><li>По Україні — Нова Пошта або Укрпошта.</li></ul>"),
    ("Чи можна купити пакування без друку і вроздріб?", "<p>Так. Продаємо гуртом і вроздріб — у <a href=\"{P}catalog/\">каталозі</a> є готові пакети, коробки, конверти, стрічки, папір тіш'ю та наповнювач із цінами. Додайте позиції в заявку, і менеджер підтвердить наявність.</p>"),
    ("Чи можна повернути товар?", "<p>Повернення можливе протягом 2 тижнів, крім індивідуальних замовлень. Якщо коробки чи пакети не підійшли за розміром, матеріалом або не виходить правильно скласти — їх можна повернути; доставку в цьому випадку оплачує клієнт.</p>"),
]

def faq_section(items=FAQ, title="Часті запитання", sec_cls="sec"):
    qa = "".join(f'<details class="qa"><summary>{esc(q)}<span class="qa__pm" aria-hidden="true"></span></summary><div class="qa__a">{a}</div></details>' for q, a in items)
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a.replace("{P}", ""))}} for q, a in items]}
    html_ = f'''<section class="{sec_cls}" id="faq"><div class="wrap faq">
  <div class="faq__aside reveal"><span class="eyebrow">FAQ</span><h2 class="h2">{title}</h2><p class="lead" style="margin-top:18px">Не знайшли відповідь? Зателефонуйте або напишіть у Viber — підкажемо формат, матеріал і тираж.</p>
    <div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:26px"><a class="btn btn--ink" href="tel:{PHONE1}">{ic("phone")} {PHONE1_T}</a><a class="btn btn--ghost" href="{VIBER1}">{ic("viber")} Viber</a></div></div>
  <div class="reveal" data-d="1">{qa}</div>
</div></section>'''
    return html_, ld

def lead_section(fid="lead", title="Розкажіть про вашу ідею —<br>ми її запакуємо", preset=None):
    return f'''<section class="sec sec--green lead-sec" id="zayavka"><div class="wrap lead-box">
  <div class="reveal">
    <span class="eyebrow">Заявка на розрахунок</span>
    <h2 class="h2">{title}</h2>
    <p style="margin-top:22px;font-size:1.12rem;font-weight:600;max-width:46ch">Допоможемо підібрати ідеальний формат, розрахуємо вартість тиражу та створимо пакування, яке закохає у себе ваших покупців.</p>
    <div class="lead-contacts">
      <a href="tel:{PHONE1}"><span class="ic">{ic("phone")}</span><span>{PHONE1_T}<small>{HOURS}</small></span></a>
      <a href="tel:{PHONE2}"><span class="ic">{ic("phone")}</span><span>{PHONE2_T}<small>Другий номер</small></span></a>
      <a href="{VIBER1}"><span class="ic">{ic("viber")}</span><span>Viber<small>Надішліть логотип чи фото прикладу</small></span></a>
      <a href="mailto:{EMAIL}"><span class="ic">{ic("mail")}</span><span>{EMAIL}<small>Для макетів і реквізитів</small></span></a>
    </div>
  </div>
  <div class="reveal" data-d="1">{calc_form(fid, preset=preset)}</div>
</div></section>
<div class="tagline-band" aria-hidden="true"><div class="wrap"><p>запакуй <span>свою</span> ідею™</p></div></div>'''

def process_section(sec_cls="sec sec--white"):
    steps = [
        ("Заявка", "Залиште заявку на сайті, зателефонуйте або напишіть у Viber. Розкажіть про продукт і задачу.", None),
        ("Консультація і ТЗ", "Підбираємо формат, матеріал і вид друку. Допомагаємо скласти технічне завдання.", None),
        ("Візуалізація", "Дизайнер адаптує макет або доопрацює логотип і покаже, як виглядатиме пакування.", "Безкоштовно"),
        ("Передоплата і виробництво", "Після погодження — передоплата 70% або 100%. Друкуємо у власному цеху в Одесі.", None),
        ("Отримання", "Самовивіз в Одесі, доставка Новою Поштою чи Укрпоштою по всій Україні.", "Одеса: безкоштовно від 5000 грн"),
    ]
    lis = "".join(f'<li class="step reveal" data-d="{i}"><span class="step__dot">{i+1:02d}</span><h3>{t}</h3><p>{d}</p>{f"<span class=step__note>{n}</span>" if n else ""}</li>' for i, (t, d, n) in enumerate(steps))
    return f'''<section class="{sec_cls}" id="yak-pratsyuyemo"><div class="wrap">
  <div class="sec-head"><div class="reveal"><span class="eyebrow">Як ми працюємо</span><h2 class="h2">Від ідеї до готового тиражу —<br>5 зрозумілих кроків</h2></div>
  <button type="button" class="btn btn--ink reveal" data-open="calc">Почати з заявки {ic("arrow","i arr")}</button></div>
  <ol class="steps">{lis}</ol>
</div></section>'''

PRINT_ON = [
    ("Пакети", "Паперові, поліетиленові, біорозкладні, кур'єрські, крафт-пакети", "layers"),
    ("Гнучке пакування й текстиль", "Дой-паки, саше, екосумки", "drop"),
    ("Коробки", "Друк на коробках будь-якого призначення — від текстилю до фастфуду", "box"),
    ("Стікери", "У тому числі за формою логотипу — для самостійного брендування пакування", "tag"),
    ("Під ваш продукт", "Виготовлення коробок і пакетів на персональне замовлення", "pen"),
]
TECH = ["Шовкотрафаретний друк", "Цифровий друк", "Флексодрук на поліетилені", "Ламінація: глянець і soft-touch", "Тиснення", "Фольгування", "УФ-лак"]

def print_section(p, sec_id="druk", heading="Друкуємо ваш логотип —<br>і бренд впізнають з першої секунди"):
    items = "".join(f'<li><span class="ic">{ic(i)}</span><span><b>{t}</b><span>{d}</span></span></li>' for t, d, i in PRINT_ON)
    chips = "".join(f'<span class="chip">{t}</span>' for t in TECH)
    return f'''<section class="sec sec--ink" id="{sec_id}"><div class="wrap print">
  <div class="print__gallery reveal">
    <figure><picture><source type="image/webp" srcset="{p}assets/img/pe-hand-440.webp"><img src="{p}assets/img/pe-hand-440.jpg" width="440" height="576" loading="lazy" alt="Поліетиленовий пакет з вирубною ручкою та друком логотипу IdeaPack"></picture><figcaption>Поліетиленовий пакет з друком</figcaption></figure>
    <figure><picture><source type="image/webp" srcset="{p}assets/img/zip-print-520.webp 520w, {p}assets/img/zip-print-900.webp 900w" sizes="(max-width:900px) 40vw, 20vw"><img src="{p}assets/img/zip-print-900.jpg" width="900" height="576" loading="lazy" alt="Матовий пакет з бігунком з повноколірним друком логотипу клієнта"></picture><figcaption>Пакет з бігунком з друком</figcaption></figure>
    <figure><picture><source type="image/webp" srcset="{p}assets/img/hero-bag-400.webp"><img src="{p}assets/img/hero-bag-400.jpg" width="400" height="346" loading="lazy" alt="Чорний паперовий пакет з логотипом"></picture><figcaption>Паперовий пакет з логотипом</figcaption></figure>
  </div>
  <div>
    <div class="reveal"><span class="eyebrow">Брендування</span><h2 class="h2">{heading}</h2>
    <p class="lead" style="margin-top:20px">Маємо власний цех друку в Одесі. Наносимо логотип на поліетилен, крафт і коробки будь-якого призначення, підбираємо покриття — від яскравого глянцю до преміального soft-touch, стійкого до подряпин.</p></div>
    <ul class="on-list reveal" data-d="1">{items}</ul>
    <div class="tech reveal" data-d="2"><h3>Технології та обробка</h3><div class="chips">{chips}</div></div>
    <div class="minrun reveal" data-d="3"><b>від 100 шт</b><p>Мінімальний тираж з друком на пакетах. Знижки на великі тиражі.</p></div>
    <div style="display:flex;flex-wrap:wrap;gap:12px;margin-top:26px" class="reveal" data-d="3"><button type="button" class="btn btn--lg" data-open="calc">Прорахувати тираж {ic("arrow","i arr")}</button><a class="btn btn--lg btn--ghost" href="{p}tekhnichni-vymohy/">Вимоги до макета</a></div>
  </div>
</div></section>'''

CHECKS = ["Працюємо з травня 2018 року", "Власний цех друку в Одесі", "Шовкотрафаретний і цифровий друк", "Зносостійкий друк на якісних матеріалах",
          "Дизайнер у команді — доопрацюємо лого", "Допомога з технічним завданням", "Безкоштовна візуалізація з друком", "Знижки на великі тиражі"]
VALUES = [
    ("Ми відверті", "Створили IdeaPack, бо маємо роки досвіду в поліграфії та рекламному бізнесі. Радимо рішення з власного досвіду й відверто попереджаємо, якщо щось може піти не так."),
    ("Ми технічні", "Виробництво невелике, але з сучасним обладнанням. Технічність — це не лише про машини: вона закладена в команді, особливо коли йдеться про ручний друк."),
    ("Ми лояльні", "Передаємо продукцію поштою, кур'єром і особисто в офісі. Готові бути гнучкими у багатьох питаннях задля вашого комфорту — бо вдячні за довіру."),
    ("Ми зацікавлені", "Часто у вас є ідея, але немає технічного бачення її реалізації. Ви звертаєтесь до нас — і починається творчий процес. Ми створюємо ваш продукт разом."),
]

def why_section(sec_cls="sec"):
    checks = "".join(f"<li>{ic('check')}<span>{c}</span></li>" for c in CHECKS)
    vals = "".join(f'<div class="value"><h3>{t}</h3><p>{d}</p></div>' for t, d in VALUES)
    return f'''<section class="{sec_cls}" id="chomu-my"><div class="wrap why">
  <div class="reveal"><span class="eyebrow">Чому IdeaPack</span>
    <p class="quote">Ми певні, що кожен якісний зміст потребує <em>гарної форми</em>. Тому створюємо пакування, яке викликає ефект «вау» ще в момент, коли ваш продукт уперше потрапляє до чиїхось рук.</p>
    <ul class="checks">{checks}</ul></div>
  <div class="values reveal" data-d="1">{vals}</div>
</div></section>'''

# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------
HITS = ['22,8х6х3 пенал білий "So sweet" на 5-ть цукерок квітковий принт №1', '10х10х5 цільнокроєна "Квітковий принт №3"',
        '15х12х5 самозбірна коробка-сумка "Made in Ukraine"', '14,5х14,5х3 пенал бежевий "So sweet" на 9-ть цукерок квітковий принт №1',
        '9х9х2,5 кришка+дно "Квітковий принт №1"', '15х12х5 самозбірна коробка-сумка "Україна сильна"',
        '14х11х3,3 пенал бежевий "So sweet" на 6-ть цукерок квітковий принт №2', '15х12х5 самозбірна коробка-сумка "Пташка"']


# ---------------------------------------------------------------------------
# Quick category icons (duotone line set: ink stroke + one green accent .a)
# ---------------------------------------------------------------------------
CAT_ICONS = {
    "bumazhnye-pakety": '<rect class="a" x="17" y="25" width="14" height="8" rx="1.5"/><path d="M10 17h28l2 25H8z"/><path d="M18 21v-6a6 6 0 0 1 12 0v6"/>',
    "pakety-kraft": '<path class="a" d="M20 37c0-7 4.5-10.5 10.5-10.5 0 6.5-4 10.5-10.5 10.5z"/><path d="M11 18h26l2 24H9z"/><path d="M18 21v-5.5c0-3.5 2.7-6.5 6-6.5s6 3 6 6.5V21" stroke-dasharray="2.2 2"/><path d="M20 37l6-6"/>',
    "polietilenovi-paketi": '<rect class="a" x="18" y="11" width="12" height="5.5" rx="2.75"/><rect x="10" y="6" width="28" height="36" rx="3"/><path d="M10 22h28" stroke-dasharray="2 3"/><path d="M15 27v9" opacity=".45"/>',
    "pakuvannia-dlia-posylok": '<rect class="a" x="12" y="24" width="16" height="10" rx="1.5"/><rect x="7" y="10" width="34" height="30" rx="2.5"/><path d="M7 17h34"/><path d="M15 28h9M15 31h5"/>',
    "korobky": '<path class="a" d="M24 6l16 8-16 8-16-8z"/><path d="M24 6l16 8v20l-16 8-16-8V14z"/><path d="M8 14l16 8 16-8M24 22v20"/><path d="M16 10l16 8"/>',
    "konverti": '<rect x="6" y="12" width="36" height="26" rx="2.5"/><path d="M6 14.5l18 12.5 18-12.5"/><circle class="a" cx="24" cy="27" r="5"/>',
    "lozhementy": '<rect class="a" x="11" y="19" width="11" height="12" rx="3"/><rect x="6" y="14" width="36" height="22" rx="3"/><rect x="26" y="19" width="11" height="12" rx="3"/><path d="M10 41h28"/>',
    "druk-logotypu": '<rect class="a" x="11" y="23" width="26" height="6" rx="1.5"/><circle cx="24" cy="9.5" r="4"/><path d="M21.5 13.5h5V19h-5zM15 19h18l3 4H12z"/><path d="M8 40h32"/><path class="ln" d="M16 35h16"/>',
}

def cat_icon(key):
    return f'<svg viewBox="0 0 48 48" aria-hidden="true">{CAT_ICONS[key]}</svg>'

QUICK_CATS = ["bumazhnye-pakety", "pakety-kraft", "polietilenovi-paketi", "pakuvannia-dlia-posylok", "korobky", "konverti", "lozhementy"]

def quick_cats(p):
    gmap = {g[0]: g for g in GROUPS}
    tiles = []
    for i, slug in enumerate(QUICK_CATS):
        _, name, _, subs = gmap[slug]
        mp = min_price(group_products(slug, subs))
        price = f"від {fmt_price(mp)} грн" if mp else "ціна за запитом"
        if slug == "pakety-kraft": price = "від 121 грн за 100&nbsp;шт"
        if slug == "polietilenovi-paketi": price = "від 160 грн за 50&nbsp;шт"
        tiles.append(f'<a class="qc reveal" data-d="{min(i,4)}" href="{p}{slug}/"><span class="qc__ic">{cat_icon(slug)}</span><span class="qc__t"><b>{esc(name)}</b><span>{price}</span></span><span class="qc__go">{ic("arrow")}</span></a>')
    tiles.append(f'<a class="qc qc--print reveal" data-d="4" href="{p}druk-logotypu/"><span class="qc__ic">{cat_icon("druk-logotypu")}</span><span class="qc__t"><b>Друк логотипу</b><span>тираж від 100&nbsp;шт</span></span><span class="qc__go">{ic("arrow")}</span></a>')
    return f'''<section class="qcats-sec" aria-labelledby="qcats-t"><div class="wrap">
  <div class="qcats-head"><h2 id="qcats-t">Популярні категорії</h2><a class="link" href="{p}catalog/">Усі 11 категорій {ic("arrow")}</a></div>
  <nav class="qcats" aria-label="Популярні категорії">{"".join(tiles)}</nav>
</div></section>'''

def build_home():
    p = "./"
    # catalog index
    rows = []
    for i, (slug, name, glyph, subs) in enumerate(GROUPS):
        prods = group_products(slug, subs)
        mp = min_price(prods)
        color = {"bag": "#1c1f22", "kraft": "#b88a5a", "banan": "rgba(255,255,255,.42)", "mailer": "#d9dcdf", "lid": "#f1efe8", "env": "#4e9a47",
                 "foam": "#3a3d40", "ribbon": "#d8343b", "tissue": "#a8dcc8", "filler": "#c9a57a", "sticker": "#67b437"}.get(glyph)
        price = f'від {fmt_price(mp)} грн<small>за шт</small>' if mp else '<small>ціна за запитом</small>'
        if slug == "pakety-kraft": price = "від 121 грн<small>за уп. 100 шт</small>"
        if slug == "polietilenovi-paketi": price = "від 160 грн<small>за уп. 50 шт</small>"
        rows.append(f'<li><a href="{p}{slug}/"><span class="cindex__n">{i+1:02d}</span><span class="cindex__t">{esc(name)}</span><span class="cindex__s">{esc(GROUP_SHORT[slug])}</span><span class="cindex__p">{price}</span><span class="cindex__go">{ic("arrow")}</span><span class="cindex__thumb">{glyph_svg(glyph, color)}</span></a></li>')
    hits = []
    allp = products_for("korobki-z-drukom")
    for h in HITS:
        for x in allp:
            if x["name"] == h: hits.append(x)
    hit_cards = "".join(product_card(x) for x in hits)
    faq_html, faq_ld = faq_section()
    art = "".join(glyph_svg(g, c) for g, c in [("bag", "#1c1f22"), ("kraft", "#b88a5a"), ("lid", "#f7f6f1"), ("env", "#4e9a47"), ("ribbon", "#d8343b"), ("zip", "#eef3f6")])
    body = f'''<section class="hero">
  <div class="wrap hero__in">
    <div>
      <span class="eyebrow">Виробництво пакування · Одеса · з 2018 року</span>
      <h1>Пакування<br>з <em>вашим логотипом</em><br>від 100&nbsp;штук</h1>
      <p class="lead">Пакети, коробки та поліграфія для бізнесу — з друком і без. Власний цех у&nbsp;Одесі, безкоштовна візуалізація та доставка по всій Україні.</p>
      <form class="qform" data-lead="callback" novalidate>
        <label class="sr-only" for="hero-phone">Ваш телефон</label>
        <input id="hero-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="Ваш номер телефону" required>
        <input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
        <button class="btn" type="submit">Отримати розрахунок {ic("arrow","i arr")}</button>
      </form>
      <p class="qform-msg" data-qmsg aria-live="polite"></p>
      <div class="hero__alt"><span>або</span><a href="{VIBER1}">{ic("viber")} Напишіть у Viber</a><a href="{p}catalog/">{ic("box")} Купити готове пакування</a></div>
    </div>
    <div class="hero__media" aria-hidden="false">
      <div class="hero__photo"><picture><source type="image/webp" srcset="{p}assets/img/hero-bag-400.webp 400w, {p}assets/img/hero-bag-665.webp 665w" sizes="(max-width:980px) 90vw, 45vw"><img src="{p}assets/img/hero-bag-665.jpg" width="665" height="576" alt="Чорний паперовий пакет з логотипом IdeaPack" fetchpriority="high"></picture></div>
      <span class="hero__tag hero__tag--1"><b>{ic("eye")}</b>Візуалізація безкоштовно</span>
      <span class="hero__tag hero__tag--2"><b>{ic("print")}</b>Шовкографія · цифровий друк</span>
      <span class="hero__tag hero__tag--3"><b>{ic("truck")}</b>Нова Пошта по Україні</span>
    </div>
  </div>
  <div class="wrap"><div class="facts">
    <div class="fact"><div><b>З травня 2018</b><span>створюємо пакування для українських брендів</span></div></div>
    <div class="fact"><div><b>Власний цех</b><span>виробництво та офіс в Одесі</span></div></div>
    <div class="fact"><div><b>Від 100 шт</b><span>мінімальний тираж з друком на пакетах</span></div></div>
    <div class="fact"><div><b>Гурт і роздріб</b><span>готове пакування в наявності</span></div></div>
  </div></div>
</section>

{quick_cats(p)}

<section class="sec" id="shcho-potribno"><div class="wrap">
  <div class="sec-head"><div class="reveal"><span class="eyebrow">З чого почнемо</span><h2 class="h2">Що вам потрібно?</h2></div><p class="lead reveal" data-d="1" style="max-width:44ch">Оберіть свій сценарій — і за кілька кліків опинитесь там, де потрібно.</p></div>
  <div class="paths">
    <a class="path path--print reveal" href="{p}druk-logotypu/">
      <div class="path__body"><span class="path__num">01 — Брендування</span><h3>Пакування з вашим логотипом</h3><p>Друкуємо на пакетах, коробках і стікерах. Допоможемо з макетом, покажемо візуалізацію, виготовимо тираж від 100 шт.</p>
      <ul class="path__list"><li>Шовкографія</li><li>Цифровий друк</li><li>Soft-touch</li><li>Тиснення</li><li>Фольгування</li></ul></div>
      <picture class="path__media"><source type="image/webp" srcset="{p}assets/img/pe-bags-520.webp 520w, {p}assets/img/pe-bags-880.webp 880w" sizes="(max-width:860px) 90vw, 44vw"><img src="{p}assets/img/pe-bags-880.jpg" width="880" height="576" loading="lazy" alt="Поліетиленові пакети з друком логотипу"></picture>
      <div class="path__foot"><span class="btn">Розрахувати друк {ic("arrow","i arr")}</span></div>
    </a>
    <a class="path path--stock reveal" data-d="1" href="{p}catalog/">
      <div class="path__body"><span class="path__num">02 — Готове пакування</span><h3>Пакування в наявності з цінами</h3><p>Паперові й поліетиленові пакети, коробки, конверти, стрічки, тіш'ю, наповнювач. Гуртом і вроздріб — додавайте в заявку.</p></div>
      <div class="path__art" aria-hidden="true">{art}</div>
      <div class="path__foot"><span class="btn btn--ink">Перейти до каталогу {ic("arrow","i arr")}</span></div>
    </a>
  </div>
</div></section>

<section class="sec sec--white" id="kataloh"><div class="wrap">
  <div class="sec-head"><div class="reveal"><span class="eyebrow">Каталог</span><h2 class="h2">11 категорій пакування<br>для будь-якого продукту</h2></div><a class="link reveal" href="{p}catalog/">Увесь каталог з цінами {ic("arrow")}</a></div>
  <ul class="cindex reveal">{"".join(rows)}</ul>
</div></section>

{print_section(p)}

<section class="sec" id="khity"><div class="wrap">
  <div class="sec-head"><div class="reveal"><span class="eyebrow">Хіти продажу</span><h2 class="h2">Коробки з друком —<br>готові до відправки</h2><p class="lead">Дизайнерські коробки для цукерок, прикрас і подарунків з авторськими принтами.</p></div><a class="link reveal" href="{p}korobki-z-drukom/">Усі коробки з друком {ic("arrow")}</a></div>
  <div class="pgrid reveal" data-d="1">{hit_cards}</div>
</div></section>

{process_section()}
{why_section()}
{faq_html}
{lead_section()}'''
    page(path="", depth=0, title="IdeaPack — пакування з логотипом від 100 шт | Виробник пакетів і коробок, Одеса",
         desc="Виготовлення та брендування пакування: паперові, крафтові й поліетиленові пакети, коробки, стікери з друком логотипу від 100 шт. Власний цех в Одесі з 2018 року, безкоштовна візуалізація, доставка по Україні.",
         body=body, schema=[ORG_LD, LOCAL_LD, faq_ld], canonical=SITE_URL + "/")

# ---------------------------------------------------------------------------
# Druk logotypu (branding landing)
# ---------------------------------------------------------------------------
def build_druk():
    p = rel(1)
    svc = [
        ("print", "Друк на пакетах", "Паперові, поліетиленові, біорозкладні, кур'єрські та крафт-пакети."),
        ("drop", "Дой-паки, саше, екосумки", "Друк на гнучкому пакуванні та текстильних сумках."),
        ("box", "Друк на коробках", "Коробки будь-якого призначення — від текстилю до фастфуду, кондитерські коробки."),
        ("tag", "Стікери", "Наліпки за формою вашого логотипу — щоб брендувати крафт-пакети чи інше пакування самостійно."),
        ("pen", "Виготовлення під замовлення", "Коробки та пакети на персональне замовлення під будь-який продукт."),
        ("spark", "Ефектна післяобробка", "Ламінація, тиснення, фольгування, УФ-лак."),
    ]
    svc_html = "".join(f'<div class="reveal" data-d="{i%3}"><span class="ic">{ic(icn)}</span><h3>{t}</h3><p>{d}</p></div>' for i, (icn, t, d) in enumerate(svc))
    faq_items = [FAQ[0], FAQ[1], FAQ[2], FAQ[3], FAQ[4]]
    faq_html, faq_ld = faq_section(faq_items, title="Питання про друк", sec_cls="sec sec--white")
    body = f'''<section class="hero"><div class="wrap hero__in">
  <div>
    {crumbs([("Головна", p), ("Друк логотипу", None)])}
    <span class="eyebrow">Брендування пакування</span>
    <h1>Друк логотипу<br>на <em>пакетах і коробках</em></h1>
    <p class="lead">Професійне виготовлення та брендування пакування у власному цеху в Одесі. Від 100 шт, з допомогою дизайнера і безкоштовною візуалізацією.</p>
    <form class="qform" data-lead="callback" novalidate>
      <label class="sr-only" for="dr-phone">Ваш телефон</label>
      <input id="dr-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel" placeholder="Ваш номер телефону" required>
      <input class="hp" type="text" name="website" tabindex="-1" autocomplete="off" aria-hidden="true">
      <button class="btn" type="submit">Прорахувати друк {ic("arrow","i arr")}</button>
    </form>
    <p class="qform-msg" data-qmsg aria-live="polite"></p>
    <div class="hero__alt"><span>або</span><a href="{VIBER1}">{ic("viber")} Надішліть логотип у Viber</a></div>
  </div>
  <div class="hero__media">
    <div class="hero__photo hero__photo--card"><picture><source type="image/webp" srcset="{p}assets/img/zip-print-520.webp 520w, {p}assets/img/zip-print-900.webp 900w" sizes="(max-width:980px) 90vw, 45vw"><img src="{p}assets/img/zip-print-900.jpg" width="900" height="576" alt="Пакет з бігунком з друком логотипу" fetchpriority="high"></picture></div>
    <span class="hero__tag hero__tag--1"><b>{ic("check")}</b>Від 100 шт</span>
    <span class="hero__tag hero__tag--2"><b>{ic("eye")}</b>Візуалізація безкоштовно</span>
  </div>
</div>
<div class="wrap"><div class="facts">
  <div class="fact"><div><b>Шовкографія</b><span>і цифровий друк</span></div></div>
  <div class="fact"><div><b>Дизайнер</b><span>у команді — доопрацюємо лого</span></div></div>
  <div class="fact"><div><b>Від 100 шт</b><span>тираж з друком на пакетах</span></div></div>
  <div class="fact"><div><b>Знижки</b><span>на великі тиражі</span></div></div>
</div></div></section>

<section class="sec"><div class="wrap">
  <div class="sec-head"><div class="reveal"><span class="eyebrow">Що ми робимо</span><h2 class="h2">На чому друкуємо</h2><p class="lead">Якісне пакування — це не лише захист товару, а й інструмент маркетингу та перший крок до лояльності клієнта.</p></div></div>
  <div class="svc">{svc_html}</div>
</div></section>

{print_section(p, sec_id="tekhnolohii", heading="Технології, які роблять<br>пакування преміальним")}
{process_section()}

<section class="sec"><div class="wrap why">
  <div class="reveal"><span class="eyebrow">Макет</span><h2 class="h2">Немає ідеального макета? Не страшно</h2>
    <p class="lead" style="margin-top:18px">Вам необов'язково розбиратися в тонкощах додрукарської підготовки. Наша команда завжди на підхваті: виправимо помилки й складемо рекомендації.</p>
    <a class="btn btn--ink" style="margin-top:26px" href="{p}tekhnichni-vymohy/">Технічні вимоги до макетів {ic("arrow","i arr")}</a></div>
  <ul class="req-list reveal" data-d="1">
    <li><div><b>Векторні файли</b><p>Corel Draw до X19 (.cdr), Adobe Illustrator до CS7 (.ai, .eps), PDF.</p></div></li>
    <li><div><b>Є лише ескіз чи растр?</b><p>Приймаємо будь-який ескіз — переведення у вектор обговорюється та оплачується окремо.</p></div></li>
    <li><div><b>Візуалізація з друком</b><p>Покажемо, як виглядатиме ваше пакування, ще до запуску тиражу — безкоштовно.</p></div></li>
  </ul>
</div></section>
{faq_html}
{lead_section(fid="drl", title="Прорахуємо друк<br>вашого логотипу")}'''
    page(path="druk-logotypu/", title="Друк логотипу на пакетах і коробках від 100 шт — Одеса | IdeaPack",
         desc="Брендування пакування в Одесі: друк логотипу на паперових, крафтових, поліетиленових пакетах і коробках від 100 шт. Шовкографія, цифровий друк, soft-touch, тиснення, фольгування. Безкоштовна візуалізація.",
         body=body, current="druk", schema=[crumbs_ld([("Головна", ""), ("Друк логотипу", "druk-logotypu/")]), faq_ld,
         {"@context": "https://schema.org", "@type": "Service", "name": "Друк логотипу на пакуванні", "provider": {"@type": "Organization", "name": "IdeaPack"}, "areaServed": "UA"}])

# ---------------------------------------------------------------------------
# Info pages
# ---------------------------------------------------------------------------
def phead(p, title, lead, crumb):
    return f'''<section class="phead"><div class="wrap">{crumbs([("Головна", p), (crumb, None)])}<h1>{title}</h1>{f'<p class="lead">{lead}</p>' if lead else ""}</div></section>'''

def aside_contact(p):
    return f'''<aside class="content__aside">
  <div class="info info--ink"><span class="ic">{ic("chat")}</span><h3>Є питання?</h3><p>Підкажемо формат, тираж і вартість доставки.</p>
    <div style="display:grid;gap:10px;margin-top:18px"><a class="btn btn--block" href="tel:{PHONE1}">{ic("phone")} {PHONE1_T}</a><a class="btn btn--block btn--ghost" href="{VIBER1}">{ic("viber")} Viber</a></div></div>
  <div class="info"><span class="ic">{ic("print")}</span><h3>Друк логотипу від 100 шт</h3><p>Візуалізація — безкоштовно.</p><button type="button" class="btn btn--ink btn--sm" style="margin-top:14px" data-open="calc">Прорахувати</button></div>
</aside>'''

def build_about():
    p = rel(1)
    svc = [("print", "Друк на пакетах", "Паперових, поліетиленових, біорозкладних, кур'єрських, крафт-пакетах."),
           ("drop", "Дой-паки, саше, екосумки, коробки", "А також друк стікерів."),
           ("pen", "Виготовлення на замовлення", "Коробки та пакети під будь-який продукт."),
           ("spark", "Ефектна післяобробка", "Ламінація, тиснення, фольгування, УФ-лак.")]
    svc_html = "".join(f'<div class="reveal" data-d="{i%3}"><span class="ic">{ic(a)}</span><h3>{b}</h3><p>{c}</p></div>' for i, (a, b, c) in enumerate(svc))
    body = f'''<section class="hero"><div class="wrap hero__in">
  <div>{crumbs([("Головна", p), ("Про нас", None)])}
    <span class="eyebrow">Про IdeaPack</span>
    <h1>Кожен якісний зміст потребує <em>гарної форми</em></h1>
    <p class="lead">Наша компанія з'явилася у травні 2018 року, щоб українські бізнеси могли презентувати свій продукт практично та естетично. Створюємо пакування, яке підвищує лояльність ваших клієнтів і викликає ефект «вау». Забагато «вау» не буває, чи не так?</p>
  </div>
  <div class="hero__media"><div class="hero__photo"><picture><source type="image/webp" srcset="{p}assets/img/hero-bag-665.webp"><img src="{p}assets/img/hero-bag-665.jpg" width="665" height="576" alt="Пакет IdeaPack з логотипом" fetchpriority="high"></picture></div></div>
</div></section>
<section class="sec"><div class="wrap">
  <div class="sec-head"><div class="reveal"><span class="eyebrow">Наші послуги</span><h2 class="h2">Що ми робимо</h2></div><a class="link reveal" href="{p}druk-logotypu/">Детальніше про друк {ic("arrow")}</a></div>
  <div class="svc">{svc_html}</div>
</div></section>
{why_section("sec sec--white")}
<section class="sec"><div class="wrap">
  <div class="sec-head"><div class="reveal"><span class="eyebrow">До зустрічі в IdeaPack</span><h2 class="h2">Всі деталі — у соцмережах і особисто</h2></div></div>
  <div class="info-grid">
    <a class="info contact-big reveal" href="tel:{PHONE1}" style="text-decoration:none"><span class="ic">{ic("phone")}</span><span>Зателефонуйте</span><b>{PHONE1_T}</b><span>{PHONE2_T}</span></a>
    <a class="info contact-big reveal" data-d="1" href="mailto:{EMAIL}" style="text-decoration:none"><span class="ic">{ic("mail")}</span><span>Напишіть нам</span><b style="font-size:1.2rem;word-break:break-all">{EMAIL}</b></a>
    <a class="info contact-big reveal" data-d="2" href="{INSTAGRAM}" target="_blank" rel="noopener" style="text-decoration:none"><span class="ic">{ic("ig")}</span><span>Instagram</span><b>@ideapack_odesa</b></a>
  </div>
</div></section>
{lead_section(fid="ab")}'''
    page(path="pro-nas/", title="Про нас — IdeaPack, виробник пакування в Одесі з 2018 року",
         desc="IdeaPack — виготовлення та брендування пакування для українського бізнесу з травня 2018 року. Власний цех друку в Одесі, дизайнер у команді, безкоштовна візуалізація.",
         body=body, current="pro", schema=[crumbs_ld([("Головна", ""), ("Про нас", "pro-nas/")]), ORG_LD])

def build_delivery():
    p = rel(1)
    body = f'''{phead(p, "Оплата, доставка<br>та повернення", "Безпечний і зручний алгоритм роботи — від оформлення замовлення до отримання продукції.", "Оплата і доставка")}
<section class="sec--tight"><div class="wrap content">
  <div>
    <h2 class="h2" id="oplata" style="font-size:clamp(1.6rem,1.2rem + 1.4vw,2.4rem);margin-bottom:22px">Оплата</h2>
    <div class="info-grid">
      <div class="info info--ink reveal"><span class="ic">{ic("card")}</span><div class="big-num">70%</div><h3 style="margin-top:10px">передоплата</h3><p>або повна передоплата — до запуску замовлення.</p></div>
      <div class="info reveal" data-d="1"><span class="ic">{ic("info")}</span><h3>Без накладеного платежу</h3><p>З оплатою на пошті при отриманні не працюємо.</p></div>
    </div>

    <h2 class="h2" id="dostavka" style="font-size:clamp(1.6rem,1.2rem + 1.4vw,2.4rem);margin:clamp(48px,6vw,72px) 0 22px">Доставка</h2>
    <ul class="kv reveal">
      <li><b>Самовивіз в Одесі</b><span>З нашого офісу: {ADDRESS}.<br>{HOURS} (крім святкових днів).</span></li>
      <li><b>По Одесі — безкоштовно</b><span>Від суми замовлення 5000 грн — Новою Поштою за попередньою домовленістю.</span></li>
      <li><b>Кур'єр по Одесі</b><span>Службами таксі — за рахунок замовника.</span></li>
      <li><b>По Україні</b><span>Нова Пошта або Укрпошта — Київ, Львів, Харків, Дніпро та інші міста.</span></li>
      <li><b>Великі гуртові замовлення</b><span>Діють умови безкоштовної доставки — уточнюйте у менеджера.</span></li>
    </ul>

    <h2 class="h2" id="povernennya" style="font-size:clamp(1.6rem,1.2rem + 1.4vw,2.4rem);margin:clamp(48px,6vw,72px) 0 22px">Обмін та повернення</h2>
    <div class="info-grid">
      <div class="info reveal"><span class="ic">{ic("return")}</span><div class="big-num">2 тижні</div><p style="margin-top:10px">на повернення — крім індивідуальних замовлень.</p></div>
      <div class="info reveal" data-d="1"><span class="ic">{ic("box")}</span><h3>Не підійшло?</h3><p>Якщо коробки або пакети не підходять за розміром, матеріалом чи не виходить правильно скласти — їх можна повернути. Доставку в цьому випадку оплачує клієнт.</p></div>
    </div>
    {inline_cta("Готові оформити замовлення?", "Залиште заявку — менеджер узгодить деталі, оплату і спосіб доставки.", btn="Залишити заявку")}
  </div>
  {aside_contact(p)}
</div></section>'''
    page(path="oplata-i-dostavka/", title="Оплата, доставка та повернення | IdeaPack",
         desc="Умови IdeaPack: передоплата 70% або 100%, самовивіз в Одесі пн–пт 9:00–18:00, безкоштовна доставка по Одесі від 5000 грн, Нова Пошта та Укрпошта по Україні, повернення протягом 2 тижнів.",
         body=body, current="oplata", schema=[crumbs_ld([("Головна", ""), ("Оплата і доставка", "oplata-i-dostavka/")])])
    # legacy URL → section
    redirect("obmin-ta-povernennya/", "oplata-i-dostavka/#povernennya", "Обмін та повернення")

def redirect(path, target, title):
    depth = path.count("/")
    p = rel(depth)
    out = ROOT / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f'''<!DOCTYPE html><html lang="uk"><head><meta charset="utf-8"><title>{esc(title)} — IdeaPack</title>
<meta name="robots" content="noindex,follow"><link rel="canonical" href="{SITE_URL}/{target}">
<meta http-equiv="refresh" content="0; url={p}{target}"><script>location.replace("{p}{target}")</script></head>
<body><p><a href="{p}{target}">{esc(title)}</a></p></body></html>''', "utf-8")

def build_contacts():
    p = rel(1)
    body = f'''{phead(p, "Контакти", "Телефонуйте, пишіть у Viber або приїжджайте на виробництво в Одесі.", "Контакти")}
<section class="sec--tight"><div class="wrap">
  <div class="info-grid" style="margin-bottom:clamp(28px,4vw,48px)">
    <div class="info reveal"><span class="ic">{ic("phone")}</span><span class="mute" style="font-weight:700;font-size:.9rem">Телефони</span>
      <a class="contact-big" href="tel:{PHONE1}"><b>{PHONE1_T}</b></a><a class="contact-big" href="tel:{PHONE2}"><b>{PHONE2_T}</b></a></div>
    <div class="info reveal" data-d="1"><span class="ic">{ic("viber")}</span><span class="mute" style="font-weight:700;font-size:.9rem">Месенджери та пошта</span>
      <div style="display:grid;gap:8px;margin-top:8px"><a class="link" href="{VIBER1}">Viber · {PHONE1_T}</a><a class="link" href="{VIBER2}">Viber · {PHONE2_T}</a><a class="link" href="mailto:{EMAIL}">{EMAIL}</a><a class="link" href="{INSTAGRAM}" target="_blank" rel="noopener">Instagram · @ideapack_odesa</a></div></div>
    <div class="info info--ink reveal" data-d="2"><span class="ic">{ic("pin")}</span><span style="font-weight:700;font-size:.9rem;color:var(--ink-mute)">Виробництво та самовивіз</span>
      <p style="color:#fff;font-weight:800;font-size:1.1rem;margin:6px 0 4px">{ADDRESS}</p><p>({ADDRESS_NOTE})</p><p style="margin-top:10px">{ic("clock","i")} {HOURS}, крім святкових днів</p></div>
  </div>
  <div class="content">
    <div class="map reveal" data-map>
      <div class="map__ph"><div>{ic("pin","i")}<p style="font-weight:800;margin:10px 0 14px">{ADDRESS}</p>
      <div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center"><button type="button" class="btn btn--ink btn--sm" data-map-load>Показати мапу</button><a class="btn btn--ghost btn--sm" href="{MAPS}" target="_blank" rel="noopener">Відкрити в Google Maps</a></div></div></div>
    </div>
    <div class="reveal" data-d="1">{calc_form("ct", title="Напишіть нам", sub="Залиште контакти — менеджер зв'яжеться в робочий час.").replace("{P}", p)}</div>
  </div>
</div></section>'''
    page(path="contacts/", title="Контакти IdeaPack — Одеса, просп. Князя Володимира Великого, 82-А",
         desc=f"Контакти IdeaPack: {PHONE1_T}, {PHONE2_T}, Viber, {EMAIL}. Виробництво та самовивіз: Одеса, просп. Князя Володимира Великого, 82-А. Пн–Пт 9:00–18:00.",
         body=body, current="contacts", schema=[crumbs_ld([("Головна", ""), ("Контакти", "contacts/")]), LOCAL_LD])

def build_requirements():
    p = rel(1)
    body = f'''{phead(p, "Технічні вимоги до макетів", "Вам необов'язково розбиратися в усіх тонкощах додрукарської підготовки. Наша команда завжди на підхваті: виправимо помилки й складемо рекомендації.", "Технічні вимоги")}
<section class="sec--tight"><div class="wrap content">
  <div>
    <div class="notice reveal">{ic("info")}<span><b>Чому це важливо?</b> Макети, які відповідають технічним вимогам, дають вищу якість продукції і скорочують час виробництва.</span></div>
    <h2 class="h3" style="margin:40px 0 16px">Файли для друку</h2>
    <ol class="req-list reveal">
      <li><div><b>Векторні формати</b><p>До друку приймаються векторні файли, створені в програмах Corel Draw до X19 (*.cdr), Adobe Illustrator до CS7 (*.ai, *.eps), PDF.</p></div></li>
      <li><div><b>Без растрових форматів</b><p>Не допускається використання растрових форматів.</p></div></li>
      <li><div><b>Немає потрібного формату?</b><p>Приймаємо до друку будь-який ескіз, але можливість переведення у векторний формат обговорюється та оплачується окремо.</p></div></li>
    </ol>
    <h2 class="h3" style="margin:40px 0 16px">Вимоги до електронного друку</h2>
    <ol class="req-list reveal">
      <li><div><b>Без растру</b><p>Файли не повинні містити растрові зображення.</p></div></li>
      <li><div><b>Кольори Pantone Solid</b><p>Колір у макеті має бути заданий за шкалою Pantone Solid — без градієнтів і півтонів.</p></div></li>
    </ol>
    <h2 class="h3" style="margin:40px 0 16px">Технологічні параметри макета</h2>
    <ol class="req-list reveal">
      <li><div><b>Товщина ліній для шовкографії</b><p>Лінії в макеті — не тонше 1 пункту (1 pt = 0,353 мм).</p></div></li>
      <li><div><b>Шрифти — у криві</b><p>Усі шрифти, використані в макеті, переведені в криві. Розмір — не менше 6 кегля (рубані) та 7 кегля (із засічками).</p></div></li>
    </ol>
    {inline_cta("Сумніваєтесь, чи підійде ваш файл?", "Надішліть його нам — перевіримо, виправимо помилки та зробимо безкоштовну візуалізацію.", btn="Надіслати запит")}
  </div>
  {aside_contact(p)}
</div></section>'''
    page(path="tekhnichni-vymohy/", title="Технічні вимоги до макетів для друку | IdeaPack",
         desc="Вимоги до макетів IdeaPack: векторні файли CDR, AI, EPS, PDF; кольори Pantone Solid; лінії від 1 pt для шовкографії; шрифти в криві. Допоможемо підготувати макет.",
         body=body, schema=[crumbs_ld([("Головна", ""), ("Технічні вимоги", "tekhnichni-vymohy/")])])

def build_legal(path, title, src):
    p = rel(1)
    t = (DATA / src).read_text("utf-8")
    t = re.sub(r"<a>([^<@]+@[^<]+)</a>", r'<a href="mailto:\1">\1</a>', t)
    t = t.replace("https://ideapack.in.ua/policy", "{P}policy/")
    t = re.sub(r"<p>\s*(\d+\.\s[^<]{3,120})</p>", r"<h2>\1</h2>", t)
    t = re.sub(r"<p>\s*<strong>\s*(\d+\.\s[^<]{3,140})</strong>\s*</p>", r"<h2>\1</h2>", t)
    t = t.replace("<h3>", "<h2>").replace("</h3>", "</h2>") if path == "privacypolicy/" else t
    body = f'''{phead(p, title, "", title)}
<section class="sec--tight"><div class="wrap"><div class="legal prose">{t}</div></div></section>'''
    page(path=path, title=f"{title} | IdeaPack", desc=f"{title} інтернет-магазину IdeaPack (ideapack.com.ua).", body=body,
         schema=[crumbs_ld([("Головна", ""), (title, path)])])

def build_thanks_404():
    p = rel(1)
    body = f'''<section class="phead" style="padding-block:clamp(64px,10vw,140px)"><div class="wrap" style="text-align:center;display:grid;justify-items:center;gap:18px">
  <div class="form-ok" style="display:block;padding:0"><div class="ok-ic">{ic("check")}</div></div>
  <h1 style="max-width:none">Дякуємо! Заявку отримано</h1><p class="lead">Менеджер зв'яжеться з вами в робочий час ({HOURS}). Терміново? Телефонуйте: <a href="tel:{PHONE1}" style="color:#fff">{PHONE1_T}</a></p>
  <div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin-top:10px"><a class="btn" href="{p}catalog/">До каталогу</a><a class="btn btn--ghost" href="{p}">На головну</a></div>
</div></section>'''
    page(path="dyakuyemo/", title="Дякуємо за заявку | IdeaPack", desc="Заявку отримано — менеджер IdeaPack зв'яжеться з вами найближчим часом.", body=body, noindex=True)
    # 404 at root, uses absolute-ish relative root links (served from any depth) -> use site-root paths
    body404 = f'''<section class="phead" style="padding-block:clamp(64px,10vw,140px)"><div class="wrap" style="text-align:center;display:grid;justify-items:center;gap:18px">
  <div style="width:140px">{glyph_svg("mbox", "#b88a5a")}</div>
  <h1 style="max-width:none">Цю сторінку не запакували</h1><p class="lead">Можливо, її перемістили під час оновлення сайту. Спробуйте каталог або головну.</p>
  <div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin-top:10px"><a class="btn" href="catalog/">До каталогу</a><a class="btn btn--ghost" href="./">На головну</a></div>
</div></section>'''
    page(path="404.html", depth=0, title="Сторінку не знайдено | IdeaPack", desc="Сторінку не знайдено.", body=body404, noindex=True)

def build_sitemap():
    today = datetime.date.today().isoformat()
    urls = [u for u in PAGES if u not in ("404.html", "dyakuyemo/")]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"  <url><loc>{SITE_URL}/{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n"
    (ROOT / "sitemap.xml").write_text(xml, "utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /dyakuyemo/\nSitemap: {SITE_URL}/sitemap.xml\n", "utf-8")

def main():
    build_home()
    build_druk()
    build_catalog_index()
    for slug, name, glyph, subs in GROUPS:
        build_category(slug, name, glyph, subs)
        for s in subs:
            build_category(s, SUB_NAME[s], SUB_GLYPH.get(s, glyph), [], parent=(slug, name, glyph, subs))
    build_about(); build_delivery(); build_contacts(); build_requirements()
    build_legal("policy/", "Політика конфіденційності", "legal-policy.html")
    build_legal("privacypolicy/", "Угода користувача", "legal-agreement.html")
    build_thanks_404()
    redirect("store-reviews/", "", "Відгуки")
    build_sitemap()
    print(f"built {len(PAGES)} pages")

if __name__ == "__main__":
    main()
