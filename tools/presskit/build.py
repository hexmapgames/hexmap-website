"""Build the press kit pages and press ZIPs in every language.

    python tools/presskit/build.py

Writes:
    presskit.html, es/presskit.html, ja/presskit.html, ko/presskit.html, zh/presskit.html
    assets/press-assets-{en,ja,ko,zh}.zip
    assets/press-assets.zip (copy of the English ZIP, kept for old links)

The creator kits (assets/creator-kit-{en,ja,ko,zh}.zip) are built outside this
repo and only linked from the page.

Sources:
    tools/presskit/template.html   page markup with {{placeholders}}
    tools/presskit/presskit.css    styles (inlined into every page)
    tools/presskit/presskit.js     lightbox script (inlined)
    tools/presskit/strings/*.json  all page text, one file per language
"""

import html
import io
import json
import os
import re
import shutil
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SITE = "https://www.hexmap.games"

# code, folder ("" for the root page), html lang, hreflang, og locale, switcher label
LANGS = [
    ("en", "", "en", "en", "en_US", "EN"),
    ("es", "es", "es", "es", "es_ES", "ES"),
    ("ja", "ja", "ja", "ja", "ja_JP", "日本語"),
    ("ko", "ko", "ko", "ko", "ko_KR", "한국어"),
    ("zh", "zh", "zh-CN", "zh-Hans", "zh_CN", "简体中文"),
]

# Languages with no localized screenshots or ZIP of their own use these.
ASSET_LANG = {"es": "en"}

SHOTS = [
    "guild-office", "guild-members", "available-contracts",
    "city-map", "guild-perks", "guild-headquarters",
    "noble-estate", "encounter", "contract-resolution",
]

# file in assets/key-art/, pixel size
KEY_ART = [
    ("key_art", "key-art.png", "1232 × 706"),
    ("key_art_no_logo_h", "key-art-no-logo-horizontal.png", "1232 × 706"),
    ("key_art_no_logo_v", "key-art-no-logo-vertical.png", "748 × 896"),
    ("steam_header", "steam-header-capsule.png", "920 × 430"),
    ("steam_small", "steam-small-capsule.png", "462 × 174"),
    ("steam_vertical", "steam-vertical-capsule.png", "748 × 896"),
    ("steam_library", "steam-library-capsule.png", "600 × 900"),
]

LOGOS = ["tgm-logo.png", "hexmap-logo.png", "HexMap-logo-white.png", "hexmap-mark.png"]

FEATURE_ICONS = [
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 4h12l4 4v12H4z"/><path d="M8 11h8M8 15h6"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="9" cy="8" r="3"/><circle cx="16" cy="11" r="2.4"/><path d="M3 20c0-3.3 2.7-5 6-5s6 1.7 6 5M14 20c0-2 1-3.5 3-3.5s4 1 4 3.5"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3v18M3 8l9-5 9 5M5 8v9a7 4 0 0 0 14 0V8"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 2 L21 7 L21 17 L12 22 L3 17 L3 7 Z"/><path d="M12 8l4.6 2.6v5L12 18l-4.6-2.6v-5z"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3l8 4v5c0 5-3.5 8-8 9-4.5-1-8-4-8-9V7z"/></svg>',
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 3"/></svg>',
]

ZOOM_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 3h6v6M9 21H3v-6M21 3l-7 7M3 21l7-7"/></svg>'


def read(path):
    with io.open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def page_url(folder):
    return f"{SITE}/{folder + '/' if folder else ''}presskit"


def asset_code(code):
    return ASSET_LANG.get(code, code)


def shot_dir(code):
    code = asset_code(code)
    return "assets/screenshots/" if code == "en" else f"assets/screenshots/{code}/"


def attr(text):
    return html.escape(html.unescape(text), quote=True)


def build_page(lang, template, css, js):
    code, folder, html_lang, _, og_locale, _ = lang
    s = json.loads(read(os.path.join(HERE, "strings", f"{code}.json")))
    root = "../" if folder else ""

    alternates = [
        f'<link rel="alternate" hreflang="{hl}" href="{page_url(f)}">'
        for (_, f, _, hl, _, _) in LANGS
    ]
    alternates.append(f'<link rel="alternate" hreflang="x-default" href="{page_url("")}">')

    lang_links = []
    for (c, f, hlang, _, _, label) in LANGS:
        href = root + (f + "/" if f else "") + "presskit.html"
        current = ' aria-current="page"' if c == code else ""
        lang_links.append(f'      <a href="{href}" hreflang="{hlang}" lang="{hlang}"{current}>{label}</a>')

    art_items = []
    for key, filename, size in KEY_ART:
        label = s["key_art_labels"][key]
        thumb = filename.replace(".png", "-thumb.jpg")
        art_items.append(
            '      <div class="art">\n'
            f'        <div class="athumb"><img src="{root}assets/key-art/{thumb}" alt="{attr(label)}" loading="lazy"></div>\n'
            '        <div class="ameta">\n'
            f'          <div class="an">{label}</div>\n'
            f'          <div class="asz">PNG · {size}</div>\n'
            f'          <a class="abtn abtn-orange" href="{root}assets/key-art/{filename}" download>{s["download"]}</a>\n'
            '        </div>\n'
            '      </div>'
        )

    shots = []
    for name in SHOTS:
        short, long_cap, alt = s["shots"][name]
        base = root + shot_dir(code) + name
        shots.append(
            f'      <div class="shot" data-full="{base}.jpg" data-cap="{attr(long_cap)}">\n'
            f'        <img src="{base}-thumb.jpg" alt="{attr(alt)}" loading="lazy">\n'
            f'        <div class="szoom">{ZOOM_ICON}</div>\n'
            f'        <div class="scap">{short}</div>\n'
            '      </div>'
        )

    features = []
    for icon, (title, body) in zip(FEATURE_ICONS, s["features"]):
        features.append(
            '      <div class="feat">\n'
            f'        <div class="fhx">{icon}</div>\n'
            f'        <h4>{title}</h4>\n'
            f'        <p>{body}</p>\n'
            '      </div>'
        )

    values = {k: v for k, v in s.items() if isinstance(v, str)}
    values.update({
        "html_lang": html_lang,
        "og_locale": og_locale,
        "root": root,
        "canonical": page_url(folder),
        "alternates": "\n".join(alternates),
        "lang_links": "\n".join(lang_links),
        "key_art_items": "\n".join(art_items),
        "shots": "\n".join(shots),
        "features": "\n".join(features),
        "full_desc": "\n".join(f"      <p>{p}</p>" for p in s["full_desc"]),
        "zip": f"{root}assets/press-assets-{asset_code(code)}.zip",
        "creator_zip": f"{root}assets/creator-kit-{asset_code(code)}.zip",
        "css": css,
        "js": js,
    })

    def sub(m):
        key = m.group(1)
        if key not in values:
            raise KeyError(f"{code}: missing string '{key}'")
        return values[key]

    out = re.sub(r"\{\{([a-z0-9_]+)\}\}", sub, template)
    write(os.path.join(ROOT, folder, "presskit.html"), out)
    return out


def build_zip(code):
    path = os.path.join(ROOT, "assets", f"press-assets-{code}.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
        for name in SHOTS:
            z.write(os.path.join(ROOT, shot_dir(code) + name + ".jpg"), f"screenshots/{name}.jpg")
        for _, filename, _ in KEY_ART:
            z.write(os.path.join(ROOT, "assets", "key-art", filename), f"key-art/{filename}")
        for filename in LOGOS:
            z.write(os.path.join(ROOT, "assets", filename), f"logos/{filename}")
    return path


def main():
    template = read(os.path.join(HERE, "template.html"))
    css = read(os.path.join(HERE, "presskit.css"))
    js = read(os.path.join(HERE, "presskit.js"))
    for lang in LANGS:
        build_page(lang, template, css, js)
        if lang[0] in ASSET_LANG:
            print(f"{lang[0]}: {page_url(lang[1])}  uses the {ASSET_LANG[lang[0]]} ZIP")
            continue
        zpath = build_zip(lang[0])
        print(f"{lang[0]}: {page_url(lang[1])}  zip {os.path.getsize(zpath) // 1024} KB")
    shutil.copyfile(
        os.path.join(ROOT, "assets", "press-assets-en.zip"),
        os.path.join(ROOT, "assets", "press-assets.zip"),
    )


if __name__ == "__main__":
    main()
