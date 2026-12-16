#!/usr/bin/env python3
"""Gera o site a partir do briefing.

Uso: python3 build.py <briefing.json> <pasta_saida>
Requer: jinja2  (pip install jinja2)
As imagens referenciadas no briefing (ex.: img/hero.webp) devem existir em <pasta_saida>/img/.
"""
import datetime
import json
import re
import shutil
import sys
import unicodedata
import urllib.parse
from pathlib import Path

try:
    from jinja2 import Environment, FileSystemLoader, StrictUndefined, Undefined
except ImportError:
    sys.exit("Falta jinja2: pip install jinja2")

SKILL = Path(__file__).resolve().parent.parent
TPL = Path(__file__).resolve().parent / "template"

THEMES = {
    "noir": {
        "theme_color": "#05162a",
        "fonts_url": "https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400;1,500&family=Plus+Jakarta+Sans:wght@300;400;500;600;700&family=Pinyon+Script&display=swap",
    },
    "classico": {
        "theme_color": "#042C63",
        "fonts_url": "https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Playfair+Display:ital,wght@0,500;0,600;0,700;1,500&display=swap",
    },
    "acolhedor": {
        "theme_color": "#faf6f1",
        "fonts_url": "https://fonts.googleapis.com/css2?family=DM+Sans:opsz,wght@9..40,400;9..40,500;9..40,600;9..40,700&family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,500;0,9..144,600;1,9..144,400;1,9..144,500&display=swap",
    },
}

# Ícones de traço (24x24), estilo Lucide.
ICONS = {
    "heart": '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "sparkle": '<path d="M12 3l1.9 5.8L20 10.7l-6.1 1.9L12 18.5l-1.9-5.9L4 10.7l6.1-1.9Z"/><path d="M19 3v4M21 5h-4"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18M8 14h.01M12 14h.01M16 14h.01M8 18h.01M12 18h.01"/>',
    "shield": '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    "tooth": '<path d="M12 5.5C10.5 4 8.6 3 6.8 3.4 4.2 4 3 6.6 3.5 9.3c.4 2.2 1.4 3.6 1.9 5.6.6 2.6.6 6.1 2.4 6.1 1.7 0 1.7-3.7 2.6-5.6.4-.9.9-1.4 1.6-1.4s1.2.5 1.6 1.4c.9 1.9.9 5.6 2.6 5.6 1.8 0 1.8-3.5 2.4-6.1.5-2 1.5-3.4 1.9-5.6.5-2.7-.7-5.3-3.3-5.9C15.4 3 13.5 4 12 5.5Z"/>',
    "stethoscope": '<path d="M11 2v2M5 2v2M5 3H4a2 2 0 0 0-2 2v4a6 6 0 0 0 12 0V5a2 2 0 0 0-2-2h-1"/><path d="M8 15a6 6 0 0 0 12 0v-3"/><circle cx="20" cy="10" r="2"/>',
    "user": '<circle cx="12" cy="8" r="5"/><path d="M20 21a8 8 0 0 0-16 0"/>',
    "pin": '<path d="M20 10c0 4.99-5.54 10.19-7.4 11.8a1 1 0 0 1-1.2 0C9.54 20.19 4 14.99 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    "chat": '<path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z"/>',
    "star": '<path d="M11.5 2.3a.53.53 0 0 1 .95 0l2.31 4.68a2.1 2.1 0 0 0 1.6 1.16l5.16.76a.53.53 0 0 1 .3.9l-3.74 3.64a2.1 2.1 0 0 0-.6 1.88l.88 5.14a.53.53 0 0 1-.77.56l-4.6-2.43a2.1 2.1 0 0 0-1.97 0L6.4 21.01a.53.53 0 0 1-.77-.56l.88-5.13a2.1 2.1 0 0 0-.6-1.88L2.16 9.8a.53.53 0 0 1 .3-.9l5.16-.76a2.1 2.1 0 0 0 1.6-1.16z"/>',
    "check": '<path d="M20 6 9 17l-5-5"/>',
    "arrow": '<path d="M5 12h14M12 5l7 7-7 7"/>',
    "bone": '<path d="M17 10c.7-.7 1.69 0 2.5 0a2.5 2.5 0 1 0 0-5 .5.5 0 0 1-.5-.5 2.5 2.5 0 1 0-5 0c0 .81.7 1.8 0 2.5l-7 7c-.7.7-1.69 0-2.5 0a2.5 2.5 0 0 0 0 5c.28 0 .5.22.5.5a2.5 2.5 0 1 0 5 0c0-.81-.7-1.8 0-2.5Z"/>',
    "activity": '<path d="M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2"/>',
    "baby": '<path d="M9 12h.01M15 12h.01M10 16c.5.3 1.2.5 2 .5s1.5-.2 2-.5"/><path d="M19 6.3a9 9 0 0 1 1.8 3.9 2 2 0 0 1 0 3.6 9 9 0 0 1-17.6 0 2 2 0 0 1 0-3.6A9 9 0 0 1 12 3c2 0 3.5 1.1 3.5 2.5s-.9 2.5-2 2.5c-.8 0-1.5-.4-1.5-1"/>',
    "eye": '<path d="M2.06 12.35a1 1 0 0 1 0-.7 10.75 10.75 0 0 1 19.88 0 1 1 0 0 1 0 .7 10.75 10.75 0 0 1-19.88 0"/><circle cx="12" cy="12" r="3"/>',
    "brain": '<path d="M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z"/><path d="M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z"/><path d="M12 5v13"/>',
    "smile": '<circle cx="12" cy="12" r="10"/><path d="M8 14s1.5 2 4 2 4-2 4-2M9 9h.01M15 9h.01"/>',
    "moon": '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
    "hammer": '<path d="m15 12-8.37 8.37a2.12 2.12 0 1 1-3-3L12 9"/><path d="M17.64 15 22 10.64"/><path d="m20.91 11.7-1.25-1.25c-.6-.6-.93-1.4-.93-2.25v-.86L16.01 4.6a5.56 5.56 0 0 0-3.94-1.64H9l.92.82A6.18 6.18 0 0 1 12 8.4v1.56l2 2h2.47l2.26 1.91"/>',
    "ruler": '<path d="M21.3 15.3a2.4 2.4 0 0 1 0 3.4l-2.6 2.6a2.4 2.4 0 0 1-3.4 0L2.7 8.7a2.41 2.41 0 0 1 0-3.4l2.6-2.6a2.41 2.41 0 0 1 3.4 0Z"/><path d="m14.5 12.5 2-2M11.5 9.5l2-2M8.5 6.5l2-2M17.5 15.5l2-2"/>',
    "clipboard": '<rect x="8" y="2" width="8" height="4" rx="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
    "home": '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .71-1.53l7-6a2 2 0 0 1 2.58 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "building": '<rect x="4" y="2" width="16" height="20" rx="2"/><path d="M9 22v-4h6v4M8 6h.01M16 6h.01M12 6h.01M12 10h.01M12 14h.01M16 10h.01M16 14h.01M8 10h.01M8 14h.01"/>',
    "trend": '<path d="M22 7 13.5 15.5 8.5 10.5 2 17"/><path d="M16 7h6v6"/>',
    "hardhat": '<path d="M10 10V5a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1v5M14 6a6 6 0 0 1 6 6v3M4 15v-3a6 6 0 0 1 6-6"/><rect x="2" y="15" width="20" height="4" rx="1"/>',
    "hl_star": '<path d="M11.5 3.3a.53.53 0 0 1 .95 0l2.31 4.68a2.1 2.1 0 0 0 1.6 1.16l5.16.76a.53.53 0 0 1 .3.9l-3.74 3.64a2.1 2.1 0 0 0-.6 1.88l.88 5.14a.53.53 0 0 1-.77.56l-4.6-2.43a2.1 2.1 0 0 0-1.97 0l-4.6 2.43a.53.53 0 0 1-.77-.56l.88-5.13a2.1 2.1 0 0 0-.6-1.88L2.16 10.8a.53.53 0 0 1 .3-.9l5.16-.76a2.1 2.1 0 0 0 1.6-1.16z"/><path class="t f" d="M12 9.6l.95 1.9 2.1.3-1.52 1.48.36 2.1L12 14.4l-1.89.98.36-2.1-1.52-1.48 2.1-.3z"/>',
    "hl_arrows": '<path d="M4 8h15M15 4l4 4-4 4"/><path class="t" d="M20 16H5M9 12l-4 4 4 4"/>',
    "hl_projeto": '<path d="M5.5 9.5 11 5l7.5 3.5-4.5 4.5z"/><path class="t" d="M14 13l4.5-4.5M16.5 11.2l-1.6-1.4"/><rect x="3" y="16" width="18" height="4" rx=".4"/><path d="M7 16v1.6M11 16v1.6M15 16v1.6M19 16v1.6"/>',
    "hl_vistoria": '<path d="M3 3h18M8 3v4"/><path class="t" d="M14 3l3.5 4"/><rect x="7" y="7" width="10" height="14" rx=".4"/><path d="M9.5 10h1.5M13 10h1.5M9.5 13h1.5M13 13h1.5M9.5 16h1.5M13 16h1.5"/>',
    "hl_orcamento": '<path d="M3.5 4h17v11.5H10l-4.5 4v-4h-2z"/><path class="t" d="M12 6.2v7.6M14.4 7.8c-.5-.7-1.3-1-2.4-1-1.3 0-2.3.6-2.3 1.6 0 2.3 4.8 1.2 4.8 3.5 0 1-1 1.7-2.4 1.7-1.1 0-2-.4-2.5-1.2"/>',
    "microscope": '<path d="M6 18h8M3 22h18M14 22a7 7 0 1 0 0-14h-1M9 14h2M9 12a2 2 0 0 1-2-2V6h6v4a2 2 0 0 1-2 2Z"/><path d="M12 6V3a1 1 0 0 0-1-1H9a1 1 0 0 0-1 1v3"/>',
}

WA_SVG = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M17.47 14.38c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.17-.17.2-.35.22-.64.07-.3-.15-1.26-.46-2.4-1.48-.88-.79-1.48-1.76-1.66-2.06-.17-.3-.02-.46.13-.6.13-.14.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.62-.92-2.22-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.8.37-.27.3-1.04 1.02-1.04 2.48 0 1.46 1.07 2.88 1.21 3.07.15.2 2.1 3.2 5.08 4.49.71.3 1.27.49 1.7.63.71.23 1.36.2 1.87.12.57-.09 1.76-.72 2-1.41.25-.7.25-1.29.17-1.41-.07-.13-.27-.2-.57-.35M12.05 21.79h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.74.98 1-3.65-.24-.37a9.86 9.86 0 0 1-1.51-5.26c0-5.45 4.44-9.88 9.89-9.88a9.82 9.82 0 0 1 6.99 2.9 9.82 9.82 0 0 1 2.89 6.99c0 5.45-4.44 9.88-9.88 9.88m8.41-18.3A11.82 11.82 0 0 0 12.05 0C5.5 0 .16 5.34.16 11.89c0 2.1.55 4.14 1.59 5.94L.06 24l6.31-1.65a11.88 11.88 0 0 0 5.68 1.45h.01c6.55 0 11.89-5.34 11.89-11.89 0-3.18-1.24-6.16-3.49-8.41"/></svg>'

# Palavras que costumam violar CFM/CFO (aviso, não bloqueio).
RISKY = [r"\bgarant", r"\b100 ?%", r"\bsem dor\b", r"\bdefinitiv", r"\bo melhor\b", r"\ba melhor\b",
         r"\bmilagr", r"\bpromo[cç][aã]o\b", r"\bgr[aá]tis\b", r"\bdesconto\b", r"\bresultado garantido"]


def strip_accents(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def walk_strings(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_strings(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        yield path, obj


def jsonld(b):
    data = {
        "@context": "https://schema.org",
        "@type": "GeneralContractor",
        "name": b["nome"],
        "description": b["seo"]["description"],
        "telephone": "+" + b["whatsapp"],
        "url": (b.get("dominio") or "") + "/",
        "image": (b.get("dominio") or "") + "/" + b["hero"]["imagem"],
        "areaServed": [l["nome"] for l in b.get("locais", [])],
    }
    if b.get("instagram"):
        data["sameAs"] = [f'https://instagram.com/{b["instagram"]}']
    return json.dumps(data, ensure_ascii=False)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    brief_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    b = json.loads(brief_path.read_text(encoding="utf-8"))
    b.setdefault("tema", "noir")
    if b["tema"] not in THEMES:
        sys.exit(f'tema inválido: {b["tema"]} (use {", ".join(THEMES)})')
    for key in ("nome", "titulo_profissional", "cidade", "whatsapp",
                "seo", "hero", "beneficios", "sobre", "tratamentos", "faq", "locais", "agendamento"):
        if key not in b:
            sys.exit(f"briefing sem o campo obrigatório: {key}")
    b["whatsapp"] = re.sub(r"\D", "", b["whatsapp"])
    for opt in ("cores", "logo", "destaques", "para_quem", "depoimentos", "resultados", "rodape", "rqe", "email",
                "instagram", "dominio", "especialidade", "preloader", "genero", "registro", "local_titulo", "local_destaque"):
        b.setdefault(opt, None)
    if b.get("dominio"):
        b["dominio"] = b["dominio"].rstrip("/")

    base_msg = b.get("whatsapp_msg") or f"Olá, {b['nome']}! Vim pelo site e gostaria de um orçamento."
    b["whatsapp_msg"] = base_msg
    w = b["whatsapp"][2:] if b["whatsapp"].startswith("55") else b["whatsapp"]
    b["whatsapp_fmt"] = f"({w[:2]}) {w[2:-4]}-{w[-4:]}" if len(w) >= 10 else w

    def wa_link(bairro=None):
        msg = base_msg
        if bairro and len(b["locais"]) > 1:
            msg = msg.rstrip(".!") + f" em {bairro}."
        return f'https://wa.me/{b["whatsapp"]}?text={urllib.parse.quote(msg)}'

    monogram = b.get("monograma") or strip_accents(b["nome"])[0].upper()
    fav = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="32" fill="'
           f'{(b.get("cores") or {}).get("accent") or THEMES[b["tema"]]["theme_color"]}"/>'
           f'<text x="32" y="42" font-family="Georgia,serif" font-style="italic" font-size="28" fill="white" '
           f'text-anchor="middle">{monogram}</text></svg>')

    env = Environment(loader=FileSystemLoader(str(TPL)), autoescape=True, trim_blocks=True, lstrip_blocks=True)
    ctx = dict(b)
    ctx.update(
        THEME=THEMES[b["tema"]], ICONS=ICONS, WA_SVG=WA_SVG, WA_LINK=wa_link(), wa_link=wa_link,
        MONOGRAM=monogram, FAVICON=urllib.parse.quote(fav), JSONLD=jsonld(b),
        HOJE=datetime.date.today().strftime("%d/%m/%Y"),
    )

    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(env.get_template("index.html.j2").render(**ctx), encoding="utf-8")
    (out / "politica-de-privacidade.html").write_text(env.get_template("privacidade.html.j2").render(**ctx), encoding="utf-8")
    for d in ("css", "js"):
        shutil.copytree(TPL / d, out / d, dirs_exist_ok=True)
    dom = b.get("dominio") or ""
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n" + (f"Sitemap: {dom}/sitemap.xml\n" if dom else ""), encoding="utf-8")
    if dom:
        (out / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f"  <url><loc>{dom}/</loc><lastmod>{datetime.date.today()}</lastmod></url>\n</urlset>\n", encoding="utf-8")

    # ---- Avisos ----
    warns = []
    for path, s in walk_strings(b):
        if path.startswith("_"):
            continue
        if "TODO" in s:
            warns.append(f"TODO pendente em {path}: {s}")
        if path.endswith(("imagem", "imagem_mobile", "imagem_fundo", "src", "antes", "depois")) and s and not (out / s).exists():
            warns.append(f"imagem não encontrada: {out / s}  ({path})")
        low = s.lower()
        for pat in RISKY:
            if re.search(pat, low):
                warns.append(f"revisar promessa/claim em {path}: \"{s[:80]}\"")
                break
    if len(b["seo"]["description"]) > 160:
        warns.append(f'seo.description tem {len(b["seo"]["description"])} caracteres (ideal ≤ 160)')
    if b.get("depoimentos") and not b["depoimentos"].get("itens") and not b["depoimentos"].get("link_avaliacoes"):
        warns.append("depoimentos sem itens nem link — remova o bloco para esconder a seção")

    print(f"✓ Site gerado em {out.resolve()}")
    for w in warns:
        print("  ! " + w)


if __name__ == "__main__":
    main()
