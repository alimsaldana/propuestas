"""Generador de muestras y webs para clínicas dentales (plantilla completa).

Uso, desde la raíz del repositorio:
  python3 plantilla/generar.py nueva <slug>            crea <slug>/datos.json a partir del ejemplo
  python3 plantilla/generar.py muestra <slug> [...]    genera <slug>/index.html desde <slug>/datos.json
  python3 plantilla/generar.py muestra --todas         vuelve a generar todas las carpetas que tienen datos.json
  python3 plantilla/generar.py vista <slug> [...]      hace la imagen vista.jpg (necesita playwright con chromium)
  python3 plantilla/generar.py estado <slug> <estado> [nota]   cambia el estado de la clínica en clinicas.csv
  python3 plantilla/generar.py lista [estado]          muestra las clínicas y su estado

La plantilla completa tiene: portada, franja de confianza, tratamientos con íconos, sección del doctor,
reseñas reales de Google, primera cita en 3 pasos, preguntas frecuentes, mapa y botón flotante de WhatsApp.
El diseño (portada, paleta, tipografía, botones, menú, servicios y banda de opiniones) se elige solo la
primera vez, sin repetir paleta ni tipografía de los últimos 12 diseños (plantilla/historial_disenos.json),
y se guarda en datos.json para que la página salga igual cada vez que se vuelva a generar.
Solo usa la biblioteca estándar de Python; Pillow es opcional (mide la foto para elegir la portada).
"""
import argparse, base64, csv, datetime, functools, html, http.server, json, os, random, re, shutil, socketserver, threading, urllib.parse

E = html.escape
ARROW = '<svg class="m-arrow" viewBox="0 0 12 12" aria-hidden="true"><path class="m-arrow__stem" d="M1 6h8"/><path class="m-arrow__head" d="M4.5 2.5 8 6l-3.5 3.5"/></svg>'
STAR = '<svg viewBox="0 0 24 24" width="18" height="18" fill="#E5A82E" aria-hidden="true"><path d="M12 2.5l2.9 6 6.6.9-4.8 4.6 1.2 6.5L12 17.4l-5.9 3.1 1.2-6.5L2.5 9.4l6.6-.9z"/></svg>'

# Paletas claras de la biblioteca de Taste aptas para una clínica (sin violeta, sin fondos oscuros)
PALETTES = ["white-link-blue", "cool-white-slate", "white-navy-tab", "three-stones", "teal-on-paper", "linen-harbour",
            "clay-pine", "olive-on-bone", "putty-black-teal", "rose-grey-green", "warm-paper-walnut", "plaster-rose",
            "swap-pastels", "mint-pink-accounts", "limewash-ochre", "stone-blueprint"]
TYPES = ["hanken", "schibsted", "instrument", "onest", "manrope", "red-hat", "gabarito", "outfit", "albert", "figtree",
         "work-sans", "rethink", "bricolage", "newsreader", "source-serif", "fraunces", "literata", "lora", "besley", "garamond"]
FONTFILES = {"Hanken Grotesk": "[wght]", "Schibsted Grotesk": "[wght]", "Instrument Sans": "[wdth,wght]", "Onest": "[wght]",
             "Manrope": "[wght]", "Red Hat Display": "[wght]", "Red Hat Text": "[wght]", "Gabarito": "[wght]", "Figtree": "[wght]",
             "Outfit": "[wght]", "Albert Sans": "[wght]", "Work Sans": "[wght]", "Rethink Sans": "[wght]",
             "Bricolage Grotesque": "[opsz,wdth,wght]", "Newsreader": "[opsz,wght]", "Source Serif 4": "[opsz,wght]",
             "Libre Franklin": "[wght]", "Fraunces": "[SOFT,WONK,opsz,wght]", "Literata": "[opsz,wght]", "Lora": "[wght]",
             "Nunito Sans": "[YTLC,opsz,wdth,wght]", "Besley": "[wght]", "EB Garamond": "[wght]", "Jost": "[wght]"}
BRAND_OK = ["cool-white-slate", "teal-on-paper", "linen-harbour", "clay-pine", "olive-on-bone", "putty-black-teal",
            "three-stones", "warm-paper-walnut", "plaster-rose", "swap-pastels"]
HEROES_WIDE = ["photo-left", "photo-right", "centre", "duo", "brand-split", "split-mirror", "brand-duo"]
HEROES_TALL = ["split", "split-mirror", "split-foot", "split-stack", "duo", "brand-split", "brand-duo", "brand-mirror"]
BUTTONS = ["solid", "pill", "tonal", "arrow", "block"]
NAVS = ["nav", "nav nav--split", "nav nav--centre"]
MARKS = ["ring", "arc", "stack", "dots", "initial", "wordmark"]
SERVICES = ["rows", "cards", "numbered"]
RHYTHM = ["dark-band", "surface-pairs", "space"]


# Íconos Lucide (ISC), incrustados para no depender de la red
ICONS = {"sparkles": "<path d=\"M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z\" /> <path d=\"M20 2v4\" /> <path d=\"M22 4h-4\" /> <circle cx=\"4\" cy=\"20\" r=\"2\" />", "smile": "<path d=\"M15 10V9\" /> <path d=\"M16.472 15a6 6 0 0 1-8.943 0\" /> <path d=\"M9 10V9\" /> <circle cx=\"12\" cy=\"12\" r=\"10\" />", "baby": "<path d=\"M10 16c.5.3 1.2.5 2 .5s1.5-.2 2-.5\" /> <path d=\"M15 12h.01\" /> <path d=\"M19.38 6.813A9 9 0 0 1 20.8 10.2a2 2 0 0 1 0 3.6 9 9 0 0 1-17.6 0 2 2 0 0 1 0-3.6A9 9 0 0 1 12 3c2 0 3.5 1.1 3.5 2.5s-.9 2.5-2 2.5c-.8 0-1.5-.4-1.5-1\" /> <path d=\"M9 12h.01\" />", "shield-check": "<path d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\" /> <path d=\"m9 12 2 2 4-4\" />", "stethoscope": "<path d=\"M11 2v2\" /> <path d=\"M5 2v2\" /> <path d=\"M5 3H4a2 2 0 0 0-2 2v4a6 6 0 0 0 12 0V5a2 2 0 0 0-2-2h-1\" /> <path d=\"M8 15a6 6 0 0 0 12 0v-3\" /> <circle cx=\"20\" cy=\"10\" r=\"2\" />", "clipboard-check": "<rect width=\"8\" height=\"4\" x=\"8\" y=\"2\" rx=\"1\" ry=\"1\" /> <path d=\"M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2\" /> <path d=\"m9 14 2 2 4-4\" />", "calendar-check": "<path d=\"M8 2v3\" /> <path d=\"M16 2v3\" /> <rect x=\"3\" y=\"3\" width=\"18\" height=\"18\" rx=\"2\" /> <path d=\"M3 9h18\" /> <path d=\"m9 15 2 2 4-4\" />", "heart-handshake": "<path d=\"M19.414 14.414C21 12.828 22 11.5 22 9.5a5.5 5.5 0 0 0-9.591-3.676.6.6 0 0 1-.818.001A5.5 5.5 0 0 0 2 9.5c0 2.3 1.5 4 3 5.5l5.535 5.362a2 2 0 0 0 2.879.052 2.12 2.12 0 0 0-.004-3 2.124 2.124 0 1 0 3-3 2.124 2.124 0 0 0 3.004 0 2 2 0 0 0 0-2.828l-1.881-1.882a2.41 2.41 0 0 0-3.409 0l-1.71 1.71a2 2 0 0 1-2.828 0 2 2 0 0 1 0-2.828l2.823-2.762\" />", "star": "<path d=\"M11.525 2.295a.53.53 0 0 1 .95 0l2.31 4.679a2.12 2.12 0 0 0 1.595 1.16l5.166.756a.53.53 0 0 1 .294.904l-3.736 3.638a2.12 2.12 0 0 0-.611 1.878l.882 5.14a.53.53 0 0 1-.771.56l-4.618-2.428a2.12 2.12 0 0 0-1.973 0L6.396 21.01a.53.53 0 0 1-.77-.56l.881-5.139a2.12 2.12 0 0 0-.611-1.879L2.16 9.795a.53.53 0 0 1 .294-.906l5.165-.755a2.12 2.12 0 0 0 1.597-1.16z\" />", "map-pin": "<path d=\"M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0\" /> <circle cx=\"12\" cy=\"10\" r=\"3\" />", "clock": "<circle cx=\"12\" cy=\"12\" r=\"10\" /> <path d=\"M12 6v6l4 2\" />", "message-circle": "<path d=\"M2.992 16.342a2 2 0 0 1 .094 1.167l-1.065 3.29a1 1 0 0 0 1.236 1.168l3.413-.998a2 2 0 0 1 1.099.092 10 10 0 1 0-4.777-4.719\" />", "scan-search": "<path d=\"M3 7V5a2 2 0 0 1 2-2h2\" /> <path d=\"M17 3h2a2 2 0 0 1 2 2v2\" /> <path d=\"M21 17v2a2 2 0 0 1-2 2h-2\" /> <path d=\"M7 21H5a2 2 0 0 1-2-2v-2\" /> <circle cx=\"12\" cy=\"12\" r=\"3\" /> <path d=\"m16 16-1.9-1.9\" />", "badge-check": "<path d=\"M3.85 8.62a4 4 0 0 1 4.78-4.77 4 4 0 0 1 6.74 0 4 4 0 0 1 4.78 4.78 4 4 0 0 1 0 6.74 4 4 0 0 1-4.77 4.78 4 4 0 0 1-6.75 0 4 4 0 0 1-4.78-4.77 4 4 0 0 1 0-6.76\" /> <path d=\"m16 9-5.5 5.5L8 12\" />", "users": "<path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" /> <path d=\"M16 3.128a4 4 0 0 1 0 7.744\" /> <path d=\"M22 21v-2a4 4 0 0 0-3-3.87\" /> <circle cx=\"9\" cy=\"7\" r=\"4\" />", "sparkle": "<path d=\"M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z\" />", "shield-plus": "<path d=\"M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z\" /> <path d=\"M9 12h6\" /> <path d=\"M12 9v6\" />", "hand-heart": "<path d=\"M11 14h2a2 2 0 0 0 0-4h-3c-.6 0-1.1.2-1.4.6L3 16\" /> <path d=\"m14.45 13.39 5.05-4.694C20.196 8 21 6.85 21 5.75a2.75 2.75 0 0 0-4.797-1.837.276.276 0 0 1-.406 0A2.75 2.75 0 0 0 11 5.75c0 1.2.802 2.248 1.5 2.946L16 11.95\" /> <path d=\"m2 15 6 6\" /> <path d=\"m7 20 1.6-1.4c.3-.4.8-.6 1.4-.6h4c1.1 0 2.1-.4 2.8-1.2l4.6-4.4a1 1 0 0 0-2.75-2.91\" />", "navigation": "<path d=\"M10.03 15.76a3 3 0 0 0-1.8-1.8l-5.71-2.08a1 1 0 0 1 .1-1.8l17-7a1 1 0 0 1 1.3 1.3l-7 17a1 1 0 0 1-1.86-.04z\" />", "chevron-down": "<path d=\"m6 9 6 6 6-6\" />", "quote": "<path d=\"M16 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2 1 1 0 0 1 1 1v1a2 2 0 0 1-2 2 1 1 0 0 0-1 1v2a1 1 0 0 0 1 1 6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z\" /> <path d=\"M5 3a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2 1 1 0 0 1 1 1v1a2 2 0 0 1-2 2 1 1 0 0 0-1 1v2a1 1 0 0 0 1 1 6 6 0 0 0 6-6V5a2 2 0 0 0-2-2z\" />", "check": "<path d=\"M20 6 9 17l-5-5\" />"}


def icon(n, cls="ic"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS.get(n, ICONS["stethoscope"])}</svg>'


WA_SVG = '<svg viewBox="0 0 32 32" width="28" height="28" aria-hidden="true"><path fill="currentColor" d="M16 3a13 13 0 0 0-11.2 19.6L3 29l6.6-1.7A13 13 0 1 0 16 3zm0 23.6c-2 0-4-.5-5.7-1.6l-.4-.2-3.9 1 1-3.8-.3-.4A10.6 10.6 0 1 1 16 26.6zm5.8-7.9c-.3-.2-1.9-.9-2.2-1s-.5-.2-.7.2-.8 1-1 1.2-.4.2-.7 0a8.7 8.7 0 0 1-4.3-3.8c-.3-.5.3-.5.9-1.6a.6.6 0 0 0 0-.5l-1-2.4c-.3-.6-.5-.5-.7-.5h-.6a1.2 1.2 0 0 0-.9.4 3.6 3.6 0 0 0-1.1 2.7 6.3 6.3 0 0 0 1.3 3.3 14.4 14.4 0 0 0 5.5 4.9c2 .9 2.9 1 3.9.8a3.4 3.4 0 0 0 2.2-1.6 2.8 2.8 0 0 0 .2-1.6c-.1-.2-.3-.3-.6-.4z"/></svg>'

SVC_ICON = [("limpi", "sparkles"), ("profil", "sparkles"), ("ortodon", "smile"), ("bracket", "smile"), ("niñ", "baby"),
            ("odontoped", "baby"), ("evalua", "scan-search"), ("diagn", "scan-search"), ("control", "calendar-check"),
            ("extrac", "shield-plus"), ("muela", "shield-plus"), ("cirug", "shield-plus"), ("curaci", "shield-check"),
            ("resina", "shield-check"), ("endodon", "stethoscope"), ("conducto", "stethoscope"), ("implant", "badge-check"),
            ("blanque", "sparkle"), ("estétic", "sparkle"), ("urgenc", "heart-handshake"), ("especialist", "users"),
            ("adulto", "users"), ("general", "stethoscope"), ("periodon", "hand-heart"), ("prótes", "badge-check")]


def svc_icon(name):
    n = name.lower()
    for k, v in SVC_ICON:
        if k in n:
            return v
    return "clipboard-check"


def initials(name):
    w = [x for x in re.sub(r"^(Dra?\.?|Doctora?)\s+", "", name).split() if x[0].isalpha()]
    return (w[0][0] + (w[1][0] if len(w) > 1 else "")).upper()


# ------------------------------------------------------------------ elegir diseño
def photo_ratio(c):
    try:
        from PIL import Image
        w, h = Image.open(c["photos"][0]).size
        return w / h
    except Exception:
        return None


def pick_design(c, hist, today, rng):
    d = dict(c.get("design") or {})
    recent = hist[-12:]
    used_p = {x["palette"] for x in recent} | {x["palette"] for x in today}
    used_t = {x["type"] for x in recent} | {x["type"] for x in today}
    r = photo_ratio(c) if c.get("photos") else None
    if r is None:
        heroes = ["type", "brand-type", "statement", "brand-statement"]
    elif r >= 1.3:
        heroes = HEROES_WIDE
    else:
        heroes = HEROES_TALL
    taken_h = [x["hero"] for x in today]
    last5 = {x["hero"] for x in hist[-5:]}
    base = lambda h: h.replace("brand-", "").split("-")[0]
    nbrand = sum(1 for x in taken_h if x.startswith("brand-"))
    pool = [h for h in heroes if h not in taken_h and h not in last5 and base(h) not in {base(x) for x in taken_h[-1:]}
            and not (h.startswith("brand-") and nbrand >= 2)]
    pool = pool or [h for h in heroes if h not in taken_h] or heroes
    d.setdefault("hero", rng.choice(pool))
    pals = BRAND_OK if d["hero"].startswith("brand-") else PALETTES
    d.setdefault("palette", rng.choice([p for p in pals if p not in used_p] or pals))
    d.setdefault("type", rng.choice([t for t in TYPES if t not in used_t] or TYPES))
    for key, opts in (("buttons", BUTTONS), ("nav", NAVS), ("mark", MARKS), ("services", SERVICES), ("rhythm", RHYTHM)):
        taken = [x.get(key) for x in today]
        d.setdefault(key, rng.choice([o for o in opts if o not in taken] or opts))
    return d



# ------------------------------------------------------------------ página
def wa(c):
    return f"https://wa.me/{c['phone']}"


def btns(c, d):
    return (f'<div class="btn-row"><a class="btn btn--primary" href="{wa(c)}">Agendar por WhatsApp{ARROW}</a>'
            f'<a class="btn btn--secondary" href="#tratamientos">Ver tratamientos</a></div>')


def kicker(c):
    return f'<p class="hero__kicker"><span class="dot" aria-hidden="true"></span>{E(c["rating"])} en Google, {c["reviews"]} reseñas</p>'


def float_card(c):
    f = c.get("float") or [c["hours_rows"][0][0], c["hours_rows"][0][1], "Citas por WhatsApp"]
    return (f'<div class="ly-float"><div class="ly-float__row"><span class="ly-live">{E(f[0])}</span><span>{E(f[1])}</span></div>'
            f'<div class="ly-float__title">{E(f[2])}</div></div>')


def hero(c, d):
    h = d["hero"]
    if h.startswith("brand-"):
        inner = hero(c, dict(d, hero={"brand-split": "split", "brand-duo": "duo", "brand-mirror": "split-mirror", "brand-type": "type", "brand-statement": "statement"}[h]))
        return inner.replace('<section class="hero ', '<section class="ground-brand hero ', 1)
    img = f'img/{os.path.basename(c["photos"][0])}' if c.get("photos") else ""
    alt = E(c.get("alt", c["name"]))
    if h in ("photo-left", "photo-right"):
        facts = [["Nota", f"{c['rating']} en Google"], ["Reseñas", f"{c['reviews']} pacientes"],
                 ["Horario", c["hours_rows"][0][0]], ["Lugar", c["districts"]]]
        fx = "".join(f"<div><dt>{E(a)}</dt><dd>{E(b)}</dd></div>" for a, b in facts)
        side = "left" if h == "photo-left" else "right"
        pos = "65% 50%" if side == "left" else "35% 50%"
        return f'''<section class="hero hero--photo" data-enter data-calm="{side}" aria-labelledby="hero-h">
    <img class="hero__bg" src="{img}" alt="{alt}" style="--ly-pos: {pos}; --ly-pos-phone: 50% 50%" fetchpriority="high">
    <div class="wrap"><div class="hero-text"><div class="hero__text">
      <h1 id="hero-h">{E(c['h1'])}</h1><p class="hero__lead">{E(c['lead'])}</p>{btns(c, d)}
    </div><dl class="hero__facts">{fx}</dl></div></div>
  </section>'''
    if h == "centre":
        return f'''<section class="hero hero--centre" data-enter aria-labelledby="hero-h">
    <div class="wrap"><div class="hero-text cx">
      {kicker(c)}<h1 id="hero-h">{E(c['h1'])}</h1><p class="hero__lead">{E(c['lead'])}</p>{btns(c, d)}
      <div class="cx-media"><img src="{img}" alt="{alt}" fetchpriority="high"></div>
    </div></div>
  </section>'''
    if h == "duo":
        return f'''<section class="hero hero--duo" data-enter aria-labelledby="hero-h">
    <div class="wrap"><div class="hero-text duo">
      <div class="duo-top">{kicker(c)}<h1 id="hero-h">{E(c['h1'])}</h1></div>
      <div class="grid duo-bottom"><div class="span-5 duo-copy"><p class="hero__lead">{E(c['lead'])}</p>{btns(c, d)}</div>
      <div class="span-6 start-7 duo-media"><img src="{img}" alt="{alt}" fetchpriority="high"></div></div>
    </div></div>
  </section>'''
    if h == "statement":
        hr = c["hours_rows"][0]
        facts = [["Google", f"{c['rating']} con {c['reviews']} reseñas"], [hr[0], hr[1]], ["Dirección", c["address"].split(",")[0]]]
        fx = "".join(f"<div><dt>{E(a)}</dt><dd>{E(b)}</dd></div>" for a, b in facts)
        return f'''<section class="hero hero--statement" data-enter aria-labelledby="hero-h">
    <div class="wrap"><div class="hero-text st">
      {kicker(c)}<h1 id="hero-h">{E(c['h1'])}</h1><p class="hero__lead">{E(c['lead'])}</p>{btns(c, d)}
      <dl class="st-facts">{fx}</dl>
    </div></div>
  </section>'''
    if h == "type":
        rows = "".join(f"<dt>{E(a)}</dt><dd>{E(b)}</dd>" for a, b in c["hours_rows"])
        rv = (c.get("reviews_list") or [[None, None]])[0]
        quote = (f'<figure class="hc hc--quote">{icon("quote","ic ic--q")}<blockquote>{E(rv[0])}</blockquote>'
                 f'<figcaption>{E(rv[1])}, en Google</figcaption></figure>') if rv[0] else ""
        doc = c.get("doctor") or {}
        chip = (f'<div class="hc hc--doc"><span class="avatar">{E(initials(doc["name"]))}</span><div><strong>{E(doc["name"])}</strong>'
                f'<span>{E(doc.get("role","Odontóloga"))}</span></div></div>') if doc.get("name") else ""
        return f'''<section class="hero hero--typeonly" data-enter aria-labelledby="hero-h">
    <div class="wrap"><div class="hero-text grid tg">
      <div class="span-7 tg-main">{kicker(c)}<h1 id="hero-h">{E(c['h1'])}</h1><p class="hero__lead">{E(c['lead'])}</p>{btns(c, d)}</div>
      <aside class="span-4 start-9 tg-side hcards">
        <div class="hc hc--rate"><p class="tg-big">{E(c['rating'])}</p><div><p class="tg-stars">{STAR*5}</p>
          <p class="hc-sub">{c['reviews']} reseñas en Google</p></div></div>
        {quote}{chip}
        <div class="hc hc--hours">{icon("clock")}<dl class="hours">{rows}</dl></div>
      </aside>
    </div></div>
  </section>'''
    cls = {"split": "", "split-mirror": " is-mirror", "split-foot": " is-foot", "split-stack": " is-stack"}[h]
    return f'''<section class="hero hero--split{cls}" data-enter aria-labelledby="hero-h">
    <div class="wrap"><div class="hero-text grid hero__grid">
      <div class="hero__text span-5">{kicker(c)}<h1 id="hero-h">{E(c['h1'])}</h1><p class="hero__lead">{E(c['lead'])}</p>{btns(c, d)}</div>
      <div class="hero__media span-6 start-7"><img src="{img}" alt="{alt}" style="--ly-pos: 50% 50%" fetchpriority="high">{float_card(c)}</div>
    </div></div>
  </section>'''


PAGE_CSS = """
.hero--split.is-mirror .hero__grid>.hero__text{grid-column:8 / span 5;grid-row:1}
.hero--split.is-mirror .hero__grid>.hero__media{grid-column:1 / span 6;grid-row:1}
.hero--split.is-foot .hero__grid{align-items:stretch!important}
.hero--split.is-foot .hero__grid>.hero__text{display:flex!important;flex-direction:column;align-self:stretch!important}
.hero--split.is-foot .hero__grid>.hero__text>.btn-row{margin-top:auto!important;padding-top:24px;border-top:1px solid color-mix(in oklab,var(--ink) 14%,transparent)}
.hero--split.is-stack .btn-row{flex-direction:column;align-items:stretch;max-width:400px}
.hero--split.is-stack .btn-row .btn{justify-content:center}
@media (max-width:1023px){.hero--split.is-mirror .hero__grid>*{grid-column:auto;grid-row:auto}}
.hero--centre>.wrap,.hero--centre .cx{height:100%}
.hero--centre .cx{display:flex;flex-direction:column;align-items:center;text-align:center;gap:20px}
.hero--centre .cx h1{max-width:18ch;margin:0}.hero--centre .hero__lead{max-width:54ch;margin:0}
.hero--centre .btn-row{justify-content:center}
.hero--centre .cx-media{flex:1 1 0;min-height:200px;width:100%;margin-top:12px;border-radius:var(--r-lg);overflow:hidden}
.hero--centre .cx-media img{width:100%;height:100%;object-fit:cover;display:block}
.hero--statement>.wrap,.hero--statement .st{height:100%}
.hero--statement .st{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:22px}
.hero--statement .st h1{font-size:clamp(44px,7.4vw,110px);line-height:.98;max-width:15ch;margin:0}
.hero--statement .hero__lead{max-width:52ch;margin:0}
.hero--statement .btn-row{justify-content:center}
.st-facts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));width:100%;max-width:960px;margin:28px 0 0;border-top:1px solid color-mix(in oklab,var(--ink) 18%,transparent)}
.st-facts>div{padding:18px 16px;border-right:1px solid color-mix(in oklab,var(--ink) 14%,transparent)}
.st-facts>div:last-child{border-right:0}
.st-facts dt{font-size:13px;color:var(--muted)}.st-facts dd{margin:4px 0 0;font-weight:600}
@media (max-width:820px){.st-facts{grid-template-columns:1fr}.st-facts>div{border-right:0;border-bottom:1px solid color-mix(in oklab,var(--ink) 14%,transparent)}}
.hero--typeonly>.wrap,.hero--typeonly .tg{height:100%}
.hero--typeonly .tg{align-items:center}
.hero--duo>.wrap,.hero--duo .duo{height:100%}
.hero--duo .duo{display:flex;flex-direction:column;gap:28px}
.hero--duo .duo h1{font-size:clamp(42px,6vw,92px);line-height:1;max-width:22ch;margin:14px 0 0}
.hero--duo .duo-bottom{flex:1 1 0;min-height:0;align-items:end}
.hero--duo .duo-copy{display:grid;gap:20px;align-self:end}
.hero--duo .duo-media{height:100%;min-height:240px;border-radius:var(--r-lg);overflow:hidden}
.hero--duo .duo-media img{width:100%;height:100%;object-fit:cover;display:block}
@media (max-width:1023px){.hero--duo .duo-bottom{flex:none}.hero--duo .duo-media{height:300px}}
.ground-brand.hero .hero__kicker,.ground-brand.hero .hero__lead{color:color-mix(in oklab,var(--p-accent-ink) 85%,transparent)}
.ground-brand.hero .hero__kicker .dot{background:var(--p-accent-ink)}
.hero--typeonly .tg-main h1{font-size:clamp(44px,7vw,104px);line-height:1;margin:16px 0 24px}
.hero--typeonly .tg-side{border-top:1px solid color-mix(in oklab,var(--ink) 18%,transparent);padding-top:24px;display:grid;gap:12px}
.hero--typeonly .tg-big{font-family:var(--font-display);font-size:96px;line-height:1;margin:0}
.hero--typeonly .tg-stars{display:flex;gap:4px;margin:0}
.svc-cards .card{padding:28px;display:grid;gap:10px;align-content:start;background:var(--surface);border-radius:var(--r-lg)}
.svc-cards .num,.numlist .num{font-family:var(--font-display);color:var(--accent);font-size:20px}
.numlist{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:40px 24px}
.numlist li{display:grid;gap:8px;border-top:1px solid color-mix(in oklab,var(--ink) 16%,transparent);padding-top:20px}
.numlist .num{font-size:44px;line-height:1}
@media (max-width:820px){.numlist{grid-template-columns:1fr 1fr}}

.ic{width:22px;height:22px;flex:none}.ic--sm{width:18px;height:18px}
.ic--tile{width:44px;height:44px;padding:11px;border-radius:12px;background:color-mix(in oklab,var(--accent) 12%,transparent);color:var(--accent);box-sizing:border-box}
.trust{padding:28px 0;border-bottom:1px solid color-mix(in oklab,var(--ink) 12%,transparent)}
.trust__list{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:24px}
.trust__list li{display:flex;gap:14px;align-items:center}.trust__list strong{display:block;font-weight:600}.trust__list span{color:var(--muted);font-size:14px}
@media (max-width:820px){.trust__list{grid-template-columns:1fr 1fr;gap:18px}}
.svc-grid{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}
.svc-card,.svc-num{padding:28px;border-radius:var(--r-lg);display:grid;gap:12px;align-content:start}
.svc-card{background:var(--surface)}.svc-num{border:1px solid color-mix(in oklab,var(--ink) 14%,transparent)}
.svc-num__top{display:flex;justify-content:space-between;align-items:center}.svc-num .num{font-family:var(--font-display);color:var(--muted);font-size:20px}
.svc-card h3,.svc-num h3,.svc-row h3{margin:0;font-size:20px}.svc-card p,.svc-num p,.svc-row p{margin:0}
.svc-rows{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:1fr 1fr;column-gap:48px}
.svc-row{display:flex;gap:18px;align-items:flex-start;padding:22px 0;border-top:1px solid color-mix(in oklab,var(--ink) 14%,transparent)}
@media (max-width:1023px){.svc-grid{grid-template-columns:1fr 1fr}}@media (max-width:640px){.svc-grid,.svc-rows{grid-template-columns:1fr}}
.hcards{display:grid;gap:14px;border:0!important;padding:0!important}
.hc{background:var(--p-bg);color:var(--p-ink);border-radius:var(--r-lg);padding:20px 22px;box-shadow:0 18px 40px -24px rgba(0,0,0,.35)}
.hc--rate{display:flex;gap:18px;align-items:center}.hc--rate .tg-big{font-size:64px!important;color:var(--p-ink)}.hc-sub{margin:4px 0 0;color:var(--p-muted);font-size:14px}
.hc--quote{margin:0;display:grid;gap:8px}.hc--quote blockquote{margin:0;font-family:var(--font-display);font-size:19px;line-height:1.35}
.hc--quote figcaption{color:var(--p-muted);font-size:13px}.ic--q{color:var(--p-accent);width:26px;height:26px}
.hc--doc{display:flex;gap:14px;align-items:center}.hc--doc strong{display:block}.hc--doc span{color:var(--p-muted);font-size:14px}
.hc--hours{display:flex;gap:14px;align-items:flex-start}.hc--hours .hours{margin:0}.hc--hours .ic{color:var(--p-accent);margin-top:2px}
.avatar{width:46px;height:46px;border-radius:50%;display:grid;place-items:center;background:var(--p-accent);color:var(--p-accent-ink);font-weight:600;flex:none}
.avatar--sm{width:34px;height:34px;font-size:14px}
.doc{align-items:center}.doc-media img,.doc-mono{width:100%;aspect-ratio:4/5;object-fit:cover;border-radius:var(--r-lg);display:block}
.doc-mono{display:grid;place-items:center;background:color-mix(in oklab,var(--accent) 14%,var(--surface))}
.doc-mono span{font-family:var(--font-display);font-size:140px;color:var(--accent)}
.doc-copy{display:grid;gap:14px;justify-items:start}.doc-copy h2{margin:0}.doc-role{margin:0;color:var(--accent);font-weight:600}.doc-text{margin:0;max-width:52ch}
.doc-list{list-style:none;margin:6px 0 10px;padding:0;display:grid;gap:12px}.doc-list li{display:flex;gap:10px}.doc-list .ic{color:var(--accent);margin-top:3px}
.rv-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px}
.rv{margin:0;background:var(--p-bg);color:var(--p-ink);border-radius:var(--r-lg);padding:28px;display:grid;gap:14px;align-content:start;border:1px solid color-mix(in oklab,var(--p-ink) 10%,transparent)}
.rv__stars{display:flex;gap:2px;margin:0}.rv blockquote{margin:0;font-size:17px;line-height:1.5}
.rv figcaption{display:grid;grid-template-columns:auto 1fr;column-gap:12px;align-items:center;font-weight:600}.rv figcaption small{grid-column:2;color:var(--p-muted);font-weight:400}
.rv figcaption .avatar{grid-row:span 2}
@media (max-width:1023px){.rv-grid{grid-template-columns:1fr}}
.steps{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;counter-reset:s}
.step{position:relative;display:grid;gap:12px;padding:28px;border-radius:var(--r-lg);border:1px solid color-mix(in oklab,var(--ink) 14%,transparent)}
.step__n{position:absolute;top:22px;right:26px;font-family:var(--font-display);font-size:40px;line-height:1;color:color-mix(in oklab,var(--accent) 35%,transparent)}
.step h3,.step p{margin:0}@media (max-width:820px){.steps{grid-template-columns:1fr}}
.faq{display:grid}.faq__item{border-top:1px solid color-mix(in oklab,var(--ink) 14%,transparent)}.faq__item:last-child{border-bottom:1px solid color-mix(in oklab,var(--ink) 14%,transparent)}
.faq__item summary{list-style:none;cursor:pointer;display:flex;justify-content:space-between;gap:16px;padding:20px 0;font-weight:600;font-size:18px}
.faq__item summary::-webkit-details-marker{display:none}.faq__item p{margin:0 0 20px;color:var(--muted);max-width:60ch}
.faq__item[open] .faq__chev{transform:rotate(180deg)}.faq__chev{transition:transform .2s}
.loc{align-items:stretch}.loc-map{min-height:380px;border-radius:var(--r-lg);overflow:hidden;background:var(--surface)}
.loc-map iframe{width:100%;height:100%;min-height:380px;border:0;display:block}
.loc-card{display:grid;gap:16px;align-content:center}.loc-card h2{margin:0}.loc-line{display:flex;gap:12px;margin:0}.loc-line .ic{color:var(--accent);margin-top:3px}.loc-line .hours{margin:0}
.wa-float{position:fixed;right:22px;bottom:46px;z-index:70;width:58px;height:58px;border-radius:50%;display:grid;place-items:center;background:#1fa855;color:#fff;box-shadow:0 12px 28px -10px rgba(0,0,0,.5)}
.footer__legal{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}

main > section:not(.hero), main > .section:not(.hero), footer.closing{min-height:0!important;height:auto!important}
main > section:not(.hero) > .wrap, footer.closing > .wrap{height:auto!important;min-height:0!important}
main > .section:not(.hero){padding-block:clamp(64px,7vw,104px)}
.trust{padding-block:28px!important}
.hc .hours dt{color:var(--p-muted)}.hc .hours dd{color:var(--p-ink)}
.avatar{background:var(--p-action)!important;color:var(--p-action-ink)!important}
.doc-media img,.doc-mono{aspect-ratio:1/1}
.doc-mono{background:radial-gradient(circle at 30% 25%,color-mix(in oklab,var(--accent) 26%,var(--p-bg)),color-mix(in oklab,var(--accent) 8%,var(--p-bg)) 70%)}
.footer.closing{padding-block:clamp(56px,6vw,88px) 32px}
.faq__item summary{display:flex!important;justify-content:space-between!important;align-items:center}
@media (max-width:430px){.nav__actions{display:none!important}.nav__logo{font-size:17px!important}.nav__toggle{margin-left:auto!important}}
.ribbon-demo{position:fixed;left:0;right:0;bottom:0;z-index:60;background:var(--p-ink);color:var(--p-bg);font:500 12px/1 var(--font-text);text-align:center;padding:7px}
"""


def services(c, d):
    svc = c.get("services_detail") or [[s, ""] for s in c.get("services", [])]
    st = d["services"]
    if st == "rows":
        items = "".join(f'<li class="svc-row">{icon(svc_icon(a),"ic ic--tile")}<div><h3>{E(a)}</h3><p class="muted">{E(b)}</p></div></li>' for a, b in svc)
        return f'<ul class="svc-rows">{items}</ul>'
    if st == "numbered":
        items = "".join(f'<li class="svc-num"><div class="svc-num__top">{icon(svc_icon(a),"ic ic--tile")}<span class="num">{i+1:02d}</span></div><h3>{E(a)}</h3><p class="muted">{E(b)}</p></li>' for i, (a, b) in enumerate(svc))
        return f'<ol class="svc-grid">{items}</ol>'
    items = "".join(f'<article class="svc-card">{icon(svc_icon(a),"ic ic--tile")}<h3>{E(a)}</h3><p class="muted">{E(b)}</p></article>' for a, b in svc)
    return f'<div class="svc-grid svc-grid--cards">{items}</div>'


def trust(c):
    hr = c["hours_rows"][0]
    items = [("star", f"{c['rating']} en Google", f"{c['reviews']} reseñas de pacientes"), ("clock", hr[0], hr[1]),
             ("map-pin", c["districts"], c["address"].split(",")[0]), ("message-circle", "Citas por WhatsApp", "Escríbanos y agende")]
    li = "".join(f'<li>{icon(i,"ic ic--tile")}<div><strong>{E(a)}</strong><span>{E(b)}</span></div></li>' for i, a, b in items)
    return f'<section class="trust" aria-label="Datos de la clínica"><div class="wrap"><ul class="trust__list">{li}</ul></div></section>'


def doctor_sec(c, d, img):
    doc = c.get("doctor")
    if not doc:
        return ""
    pic = (f'<img src="{img}" alt="{E(c.get("alt",""))}">' if img and doc.get("photo") else f'<div class="doc-mono"><span>{E(initials(doc["name"]))}</span></div>')
    bl = "".join(f'<li>{icon("check","ic ic--sm")}<span><strong>{E(a)}.</strong> {E(b)}</span></li>' for a, b in c["why"])
    return f'''<section class="section" id="doctora" aria-labelledby="doc-h"><div class="wrap"><div class="grid doc">
    <div class="span-5 doc-media">{pic}</div>
    <div class="span-6 start-7 doc-copy"><p class="t-label">{E(doc.get("label","Su doctora"))}</p><h2 id="doc-h">{E(doc["name"])}</h2>
      <p class="doc-role">{E(doc.get("role",""))}</p><p class="doc-text">{E(doc.get("text",""))}</p><ul class="doc-list">{bl}</ul>
      <a class="btn btn--primary" href="{wa(c)}">Agendar con {E(doc.get("short", doc["name"]))}{ARROW}</a></div>
  </div></div></section>'''


def reviews_sec(c, d):
    rl = c.get("reviews_list") or []
    band = {"dark-band": " ground-inverse", "surface-pairs": " ground-surface", "space": ""}[d["rhythm"]]
    if not rl:
        why = "".join(f'<div class="span-4 stack-4"><h3>{E(a)}</h3><p class="muted">{E(b)}</p></div>' for a, b in c["why"])
        body = f'<div class="grid fill">{why}</div>'
    else:
        cards = "".join(f'<figure class="rv"><p class="rv__stars">{STAR*5}</p><blockquote>{E(q)}</blockquote><figcaption><span class="avatar avatar--sm">{E(a[0])}</span>{E(a)}<small>Reseña en Google</small></figcaption></figure>' for q, a in rl[:3])
        body = f'<div class="rv-grid">{cards}</div>'
    return f'''<section class="section{band}" id="opiniones" aria-labelledby="op-h"><div class="wrap">
    <div class="section-head"><h2 id="op-h">{E(c['rating'])} en Google. <span class="muted">{c['reviews']} pacientes calificaron su atención.</span></h2></div>
    {body}
  </div></section>'''


def steps_sec(c):
    st = [("message-circle", "Escríbanos por WhatsApp", "Cuéntenos qué necesita y le damos un horario."),
          ("scan-search", "Evaluación", "Revisamos su caso y le explicamos lo que encontramos."),
          ("clipboard-check", "Plan claro", "Sabe qué tratamiento sigue y cuánto cuesta antes de empezar.")]
    li = "".join(f'<li class="step"><span class="step__n">{i+1}</span>{icon(a,"ic ic--tile")}<h3>{E(b)}</h3><p class="muted">{E(t)}</p></li>' for i, (a, b, t) in enumerate(st))
    return f'''<section class="section" id="primera-cita" aria-labelledby="st-h"><div class="wrap">
    <div class="section-head"><h2 id="st-h">Su primera cita. <span class="muted">Tres pasos, sin vueltas.</span></h2></div>
    <ol class="steps">{li}</ol>
  </div></section>'''


def faq_sec(c):
    hrs = "; ".join(f"{a}: {b}" for a, b in c["hours_rows"])
    fin = lambda t: t if t.endswith(".") else t + "."
    fq = [("¿Qué días atienden?", fin(hrs)), ("¿Dónde están?", fin(c["address"]) + " También puede ver el mapa más abajo."),
          ("¿Cómo agendo una cita?", "Por WhatsApp: toque cualquier botón verde de esta página y escríbanos el día que prefiere.")]
    fq += [tuple(x) for x in c.get("faq", [])]
    det = "".join(f'<details class="faq__item"><summary>{E(q)}{icon("chevron-down","ic ic--sm faq__chev")}</summary><p>{E(a)}</p></details>' for q, a in fq)
    return f'''<section class="section" id="preguntas" aria-labelledby="fq-h"><div class="wrap"><div class="grid">
    <div class="span-4"><h2 id="fq-h">Preguntas frecuentes</h2><p class="muted">¿Otra duda? Escríbanos por WhatsApp.</p></div>
    <div class="span-7 start-6 faq">{det}</div>
  </div></div></section>'''


def location_sec(c):
    q = urllib.parse.quote(f'{c["name"]}, {c["address"]}, Lima')
    hrs = "".join(f"<dt>{E(a)}</dt><dd>{E(b)}</dd>" for a, b in c["hours_rows"])
    return f'''<section class="section" id="contacto" aria-labelledby="loc-h"><div class="wrap"><div class="grid loc">
    <div class="span-7 loc-map"><iframe title="Mapa de {E(c['name'])}" loading="lazy" referrerpolicy="no-referrer-when-downgrade" src="https://www.google.com/maps?q={q}&output=embed"></iframe></div>
    <div class="span-5 start-8 loc-card"><h2 id="loc-h">Cómo llegar</h2>
      <p class="loc-line">{icon("map-pin","ic ic--sm")}<span>{E(c['address'])}</span></p>
      <div class="loc-line">{icon("clock","ic ic--sm")}<dl class="hours">{hrs}</dl></div>
      <div class="btn-row"><a class="btn btn--primary" href="{wa(c)}">Agendar por WhatsApp{ARROW}</a>
      <a class="btn btn--secondary" href="https://www.google.com/maps/search/?api=1&query={q}">Abrir en Google Maps</a></div></div>
  </div></div></section>'''


def page(c, d, css):
    name = E(c.get("short", c["name"]))
    mk = d["mark"]
    mark = "" if mk == "wordmark" else (f'<span class="mark mark--initial" aria-hidden="true">{E(c["name"][0])}</span>' if mk == "initial" else f'<span class="mark" data-mark="{mk}" aria-hidden="true"></span>')
    band = {"dark-band": " ground-inverse", "surface-pairs": " ground-surface", "space": ""}[d["rhythm"]]
    why = "".join(f'<div class="span-4 stack-4"><h3>{E(a)}</h3><p class="muted">{E(b)}</p></div>' for a, b in c["why"])
    hrs = "".join(f"<dt>{E(a)}</dt><dd>{E(b)}</dd>" for a, b in c["hours_rows"])
    return f'''<!doctype html>
<html lang="es" data-type="service" data-radius="soft" data-buttons="{d['buttons']}" data-motion>
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{name}: {E(c['tagline'].lower())} en {E(c['districts'])}</title>
<meta name="description" content="{E(c['lead'])}"><meta name="robots" content="noindex, nofollow"><meta name="site-kind" content="other"><meta name="page-type" content="service">
<link rel="stylesheet" href="assets/system.css"><link rel="stylesheet" href="assets/ui/cards.css"><link rel="stylesheet" href="assets/motion/motion.css">
<link rel="stylesheet" href="assets/layout/layout.css"><link rel="stylesheet" href="assets/icons/icon.css">
<style>{css}</style><style>{PAGE_CSS}</style>
<script>document.documentElement.classList.add('m-enter');setTimeout(()=>document.documentElement.classList.add('m-enter-done'),700)</script>
</head>
<body>
<!-- type: service | deal: {json.dumps(d, ensure_ascii=False)} -->
<header class="{d['nav']}"><div class="wrap nav__bar">
  <a class="skip-link" href="#top">Ir al contenido</a><a class="nav__logo" href="#top">{mark}{name}</a>
  <nav class="nav__links" aria-label="Principal"><div class="nav__item"><a class="nav__link" href="#tratamientos">Tratamientos</a></div>
  <div class="nav__item"><a class="nav__link" href="#opiniones">Opiniones</a></div><div class="nav__item"><a class="nav__link" href="#preguntas">Preguntas</a></div><div class="nav__item"><a class="nav__link" href="#contacto">Ubicación</a></div></nav>
  <div class="nav__actions"><a class="btn btn--primary" href="{wa(c)}">Agendar cita</a></div>
  <button class="nav__toggle" type="button" aria-expanded="false" aria-label="Menú"><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M2 5h14M2 13h14" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg></button>
</div></header>
<main id="top">
  {hero(c, d)}
  {trust(c)}
  <section class="section" id="tratamientos" aria-labelledby="tr-h"><div class="wrap">
    <div class="section-head"><h2 id="tr-h">Tratamientos en {E(c['districts'])}. <span class="muted">{E(c.get('services_line',''))}</span></h2></div>
    {services(c, d)}
  </div></section>
  {doctor_sec(c, d, ('img/' + os.path.basename(c['photos'][0])) if c.get('photos') else '')}
  {reviews_sec(c, d)}
  {steps_sec(c)}
  {faq_sec(c)}
  {location_sec(c)}
</main>
<footer class="footer closing" aria-label="Pie de página"><div class="wrap">
  <div class="closing__cta close--type"><div class="section-head"><h2>Agende su cita por WhatsApp</h2><p>{E(c.get('close_line',''))}</p></div>
    <a class="btn btn--primary btn--xl btn--wide" href="{wa(c)}">Agendar por WhatsApp{ARROW}</a></div>
  <div class="footer__legal"><span>&copy; 2026 {E(c['name'])}</span><span>{E(c['address'])}</span></div>
</div></footer>
<a class="wa-float" href="{wa(c)}" aria-label="Escribir por WhatsApp">{WA_SVG}</a>
<div class="ribbon-demo">Propuesta de diseño para {E(c['name'])}</div>
<script type="module" src="assets/system.js"></script><script type="module" src="assets/motion/motion.js"></script><script type="module" src="assets/layout/layout.js"></script>
</body></html>'''




# ------------------------------------------------------------------ rutas
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLANTILLA = os.path.join(RAIZ, "plantilla")
BASE_URL = "https://alimsaldana.github.io/propuestas"
CSV = os.path.join(RAIZ, "clinicas.csv")
CSV_CAMPOS = ["slug", "clinica", "distrito", "estado", "fecha", "plantilla", "muestra", "web_final", "nota"]
ESTADOS = ["encontrada", "muestra lista", "muestra enviada", "respondio", "vendida", "entregada", "descartada"]


def estilos_css(palette, typ):
    """El bloque :root de una paleta y una tipografía de la biblioteca de Taste (plantilla/estilos.json)."""
    lib = json.load(open(os.path.join(PLANTILLA, "estilos.json"), encoding="utf-8"))
    if palette not in lib["palettes"]:
        raise SystemExit(f"Paleta desconocida: {palette}. Opciones: {', '.join(sorted(lib['palettes']))}")
    if typ not in lib["types"]:
        raise SystemExit(f"Tipografía desconocida: {typ}. Opciones: {', '.join(sorted(lib['types']))}")
    pv = lib["palettes"][palette]
    lines = re.findall(r"--p-[a-z-]+:\s*[^;]+;", pv)
    rows = [" ".join(lines[i:i + 4]) for i in range(0, len(lines), 4)]
    body = "\n".join("  " + r for r in rows + lib["types"][typ])
    css = ":root {\n" + body + "\n}"
    tok = dict(re.findall(r"--(p-[a-z-]+):\s*(#[0-9a-fA-F]{3,8})", css))
    fams = sorted(set(re.findall(r'--font-(?:display|text):\s*"([^"]+)"', css)))
    return css, tok, fams


def publicar(h, slug, fams):
    """Ajusta la página para GitHub Pages: rutas a ../assets, fuentes de Google y vista previa al compartir."""
    h = h.replace('href="assets/', 'href="../assets/').replace('src="assets/', 'src="../assets/')
    q = "&".join("family=" + urllib.parse.quote_plus(f) + ":wght@400;500;600;700" for f in fams)
    t = re.search(r"<title>(.*?)</title>", h).group(1)
    d = re.search(r'<meta name="description" content="([^"]*)"', h).group(1)
    extra = (f'<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
             f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{q}&display=swap">'
             f'<meta property="og:title" content="{t}"><meta property="og:description" content="Propuesta de página web. {d}">'
             f'<meta property="og:image" content="{BASE_URL}/{slug}/vista.jpg"><meta property="og:type" content="website">'
             f'<meta property="og:url" content="{BASE_URL}/{slug}/">')
    return h.replace("</title>", "</title>" + extra, 1)


def leer_csv():
    if not os.path.exists(CSV):
        return []
    with open(CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def guardar_csv(filas):
    filas.sort(key=lambda r: (r.get("fecha") or "", r["slug"]))
    with open(CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_CAMPOS, lineterminator="\n")
        w.writeheader()
        for r in filas:
            w.writerow({k: r.get(k, "") for k in CSV_CAMPOS})


def poner_estado(slug, estado, nota=None, **extra):
    if estado not in ESTADOS:
        raise SystemExit(f"Estado desconocido: {estado}. Opciones: {', '.join(ESTADOS)}")
    filas = leer_csv()
    fila = next((r for r in filas if r["slug"] == slug), None)
    if fila is None:
        fila = {"slug": slug}
        filas.append(fila)
    fila["estado"] = estado
    fila["fecha"] = datetime.date.today().isoformat()
    if nota is not None:
        fila["nota"] = nota
    for k, v in extra.items():
        if v:
            fila[k] = v
    guardar_csv(filas)
    return fila


def carpeta(slug):
    p = os.path.join(RAIZ, slug)
    if not os.path.isfile(os.path.join(p, "datos.json")):
        raise SystemExit(f"No existe {slug}/datos.json. Créalo con: python3 plantilla/generar.py nueva {slug}")
    return p


def generar_muestra(slug, hist, today, rng):
    dst = carpeta(slug)
    ruta = os.path.join(dst, "datos.json")
    c = json.load(open(ruta, encoding="utf-8"))
    c["slug"] = slug
    faltan = [k for k in ("name", "tagline", "districts", "rating", "reviews", "phone", "address", "h1", "lead",
                          "hours_rows", "services_detail", "why") if not c.get(k)]
    if faltan:
        raise SystemExit(f"{slug}/datos.json: faltan {', '.join(faltan)}")
    fotos = [p for p in c.get("photos") or []]
    for p in fotos:
        if not os.path.isfile(os.path.join(dst, p)):
            raise SystemExit(f"{slug}: no encuentro la foto {p} (va dentro de {slug}/img/)")
    nuevo = not all(k in (c.get("design") or {}) for k in ("hero", "palette", "type", "buttons", "nav", "mark", "services", "rhythm"))
    medir = dict(c, photos=[os.path.join(dst, p) for p in fotos])
    d = pick_design(medir, hist, today, rng)
    css, tok, fams = estilos_css(d["palette"], d["type"])
    h = publicar(page(c, d, css), slug, fams)
    open(os.path.join(dst, "index.html"), "w", encoding="utf-8").write(h)
    if nuevo:
        c["design"] = d
        c.pop("slug", None)
        json.dump(c, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        open(ruta, "a").write("\n")
        hist.append(dict(d, slug=slug))
    today.append(d)
    return c, d, tok


# ------------------------------------------------------------------ imagen de vista previa
MOCK = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1600px;height:1000px;font-family:'DM Sans','Figtree',sans-serif;background:radial-gradient(1200px 700px at 85% 10%,{soft} 0%,#ffffff 60%);position:relative;overflow:hidden;color:{ink}}}
.head{{position:absolute;left:80px;top:62px;right:80px;display:flex;justify-content:space-between;align-items:flex-start}}
.tag{{display:inline-block;background:{acc};color:#fff;font-weight:700;font-size:15px;padding:8px 14px;border-radius:999px}}
h1{{font-family:'Lora',serif;font-weight:600;font-size:{fs}px;margin-top:16px;line-height:1.05}} h1 span{{color:{acc};font-style:italic}}
.meta{{text-align:right;font-size:19px;line-height:1.55;opacity:.75;margin-top:8px}}
.laptop{{position:absolute;left:80px;top:238px;width:1080px}}
.screen{{background:#111;border-radius:22px 22px 0 0;padding:16px 16px 0;height:672px;overflow:hidden}} .screen img{{display:block;width:100%;border-radius:8px 8px 0 0}}
.base{{height:26px;background:linear-gradient(#e7e9ec,#c9cdd2);border-radius:0 0 26px 26px;width:1160px;margin-left:-40px;box-shadow:0 40px 60px -30px rgba(0,0,0,.45)}}
.phone{{position:absolute;right:120px;top:200px;width:330px;height:690px;background:#0d0d0f;border-radius:54px;padding:13px;box-shadow:0 50px 80px -30px rgba(0,0,0,.55)}}
.phone .in{{width:100%;height:100%;border-radius:42px;overflow:hidden;position:relative;background:{ink};padding-top:40px}} .phone img{{width:100%;display:block}}
.notch{{position:absolute;top:10px;left:50%;transform:translateX(-50%);width:96px;height:28px;background:#0d0d0f;border-radius:20px;z-index:2}}
.foot{{position:absolute;left:80px;bottom:14px;font-size:16px;opacity:.6}}
</style></head><body>
<div class="head"><div><span class="tag">Propuesta de web</span><h1>Así se vería la web de<br><span>{name}</span></h1></div>
<div class="meta">{tagline}<br>{districts}<br>★ {rating} · {reviews} reseñas</div></div>
<div class="laptop"><div class="screen"><img src="{desk}"></div><div class="base"></div></div>
<div class="phone"><div class="in"><div class="notch"></div><img src="{mob}"></div></div>
<div class="foot">Diseño de muestra · Listo para celular y computadora · Botón directo a WhatsApp</div>
</body></html>"""




def vista(slugs):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SystemExit("Para la imagen hace falta playwright: python3 -m pip install playwright && python3 -m playwright install chromium")
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Q, directory=RAIZ)); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    b64 = lambda data: "data:image/png;base64," + base64.b64encode(data).decode()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for slug in slugs:
            c = json.load(open(os.path.join(carpeta(slug), "datos.json"), encoding="utf-8"))
            d = c.get("design") or {}
            _, tok, _ = estilos_css(d["palette"], d["type"])
            url = f"http://127.0.0.1:{port}/{slug}/"
            pg = b.new_page(viewport={"width": 1440, "height": 900}); pg.goto(url); pg.wait_for_timeout(1800)
            desk = pg.screenshot(); pg.close()
            pg = b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
            pg.goto(url); pg.wait_for_timeout(1800)
            pg.evaluate("(()=>{const e=document.querySelector('#opiniones');if(e){window.scrollTo(0,e.getBoundingClientRect().top+scrollY-56)}})()"); pg.wait_for_timeout(900)
            mob = pg.screenshot(); pg.close()
            nm = c.get("short", c["name"])
            acc = tok.get("p-action", tok.get("p-accent", "#333"))
            h = MOCK.format(soft=tok.get("p-surface", "#eee"), ink=tok.get("p-ink", "#111"), acc=acc, fs=52 if len(nm) < 20 else 44,
                            name=E(nm), tagline=E(c["tagline"]), districts=E(c["districts"]), rating=E(c["rating"]), reviews=c["reviews"],
                            desk=b64(desk), mob=b64(mob))
            pg = b.new_page(viewport={"width": 1600, "height": 1000}); pg.set_content(h); pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(RAIZ, slug, "vista.jpg"), type="jpeg", quality=88); pg.close()
            print("vista", slug)
        b.close()
    srv.shutdown()


# ------------------------------------------------------------------ comandos
def main():
    ap = argparse.ArgumentParser(description="Muestras de clínicas dentales")
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("nueva"); n.add_argument("slug")
    m = sub.add_parser("muestra"); m.add_argument("slugs", nargs="*"); m.add_argument("--todas", action="store_true"); m.add_argument("--seed")
    v = sub.add_parser("vista"); v.add_argument("slugs", nargs="+")
    e = sub.add_parser("estado"); e.add_argument("slug"); e.add_argument("estado"); e.add_argument("nota", nargs="?")
    l = sub.add_parser("lista"); l.add_argument("estado", nargs="?")
    a = ap.parse_args()

    if a.cmd == "nueva":
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.slug):
            raise SystemExit("El slug va en minúsculas, sin tildes y con guiones: dra-ana-romero")
        dst = os.path.join(RAIZ, a.slug)
        if os.path.exists(dst):
            raise SystemExit(f"Ya existe la carpeta {a.slug}/. Elige otro slug para no pisar una muestra publicada.")
        os.makedirs(os.path.join(dst, "img"))
        shutil.copy(os.path.join(PLANTILLA, "ejemplo", "datos.json"), os.path.join(dst, "datos.json"))
        poner_estado(a.slug, "encontrada", muestra=f"{BASE_URL}/{a.slug}/")
        print(f"Creado {a.slug}/datos.json. Llénalo con los datos de su ficha de Google, pon la foto en {a.slug}/img/ y corre:")
        print(f"  python3 plantilla/generar.py muestra {a.slug}")
    elif a.cmd == "muestra":
        slugs = a.slugs
        if a.todas:
            slugs = sorted(x for x in os.listdir(RAIZ) if os.path.isfile(os.path.join(RAIZ, x, "datos.json")))
        if not slugs:
            raise SystemExit("Indica uno o más slugs, o --todas")
        hp = os.path.join(PLANTILLA, "historial_disenos.json")
        hist = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else []
        n0 = len(hist)
        rng = random.Random(a.seed)
        today = []
        for slug in slugs:
            c, d, _ = generar_muestra(slug, hist, today, rng)
            fila = next((r for r in leer_csv() if r["slug"] == slug), None)
            if fila is None or fila.get("estado") in ("", "encontrada"):
                poner_estado(slug, "muestra lista", plantilla="completa", clinica=c["name"], distrito=c["districts"],
                             muestra=f"{BASE_URL}/{slug}/")
            print(f"{slug}: {BASE_URL}/{slug}/  {json.dumps(d, ensure_ascii=False)}")
        if len(hist) != n0:
            json.dump(hist, open(hp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
        print("Revisa la página en el navegador antes de enviarla. Para la imagen: python3 plantilla/generar.py vista " + " ".join(slugs))
    elif a.cmd == "vista":
        vista(a.slugs)
    elif a.cmd == "estado":
        f = poner_estado(a.slug, a.estado, a.nota)
        print(f"{a.slug}: {f['estado']} ({f['fecha']})")
    elif a.cmd == "lista":
        filas = [r for r in leer_csv() if not a.estado or r.get("estado") == a.estado]
        for r in filas:
            print(f"{r.get('estado',''):16} {r.get('fecha',''):10} {r['slug']:28} {r.get('clinica','')}")
        cuenta = {}
        for r in leer_csv():
            cuenta[r.get("estado", "")] = cuenta.get(r.get("estado", ""), 0) + 1
        print("\n" + ", ".join(f"{k}: {v}" for k, v in cuenta.items()))


if __name__ == "__main__":
    main()
