#!/usr/bin/env python3
"""Compila a biblioteca de ícones personalizável a partir de `fluent-color` + `src/custom/*.svg`."""
from __future__ import annotations

import colorsys
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PACKAGE = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
VERSION = PACKAGE.get("version", "0.0.0")
LIBRARY_NAME = "New Fluent UI Icon Library"
PALETTE = json.loads((ROOT / "palette.json").read_text(encoding="utf-8"))
CONFIG = json.loads((ROOT / "icons.json").read_text(encoding="utf-8"))
CUSTOM_DIR = ROOT / "src" / "custom"
FLUENT_DIR = ROOT / "src" / "fluentui-system-icons"
DIST_DIR = ROOT / "dist"


def hex_to_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0


RED_SEMANTIC_PREFIXES = ("dismiss-circle-", "cloud-dismiss-", "calendar-cancel-", "error-circle-")


def map_color(hex_color: str, icon_name: str = "") -> str:
    raw = hex_color.strip()
    low = raw.lower()
    if low in ("none", "currentcolor", "transparent", "inherit") or not low.startswith("#"):
        return raw
    if len(low) not in (4, 7):
        return raw

    r, g, b = hex_to_rgb(low)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    deg = h * 360.0

    if l >= 0.92:
        return PALETTE["neutral"]
    if l <= 0.16:
        return PALETTE["primary_dark"]
    if (
        icon_name.startswith(RED_SEMANTIC_PREFIXES)
        and (deg >= 340 or deg <= 15)
        and s >= 0.45
        and 0.25 <= l <= 0.78
    ):
        return PALETTE["danger"] if l >= 0.48 else PALETTE["danger_dark"]
    if s < 0.14:
        if l >= 0.62:
            return PALETTE["primary_light"]
        if l >= 0.30:
            return PALETTE["primary"]
        return PALETTE["primary_dark"]
    if 8 <= deg <= 185:
        if l >= 0.59:
            return PALETTE["accent_light"]
        if l >= 0.42:
            return PALETTE["accent"]
        return PALETTE["accent_dark"]
    if l >= 0.68:
        return PALETTE["primary_light"]
    if l >= 0.48:
        return PALETTE["primary_mid"]
    if l >= 0.30:
        return PALETTE["primary"]
    return PALETTE["primary_dark"]


def namespace_ids(name: str, body: str) -> str:
    prefix = f"ic-{name}-"
    ids = re.findall(r'id="([^"]+)"', body)
    for old_id in sorted(set(ids), key=len, reverse=True):
        new_id = prefix + old_id
        body = body.replace(f'id="{old_id}"', f'id="{new_id}"')
        body = body.replace(f"url(#{old_id})", f"url(#{new_id})")
    return body


def recolor_body(name: str, body: str) -> str:
    body = namespace_ids(name, body)
    return re.sub(
        r'(stop-color|fill|stroke)="(#[0-9a-fA-F]{3,6})"',
        lambda m: f'{m.group(1)}="{map_color(m.group(2), name)}"',
        body,
    )


def parse_svg_dims(content: str) -> tuple[int, int]:
    vb = re.search(r'viewBox="0\s+0\s+(\d+)\s+(\d+)"', content, re.I)
    if vb:
        return int(vb.group(1)), int(vb.group(2))
    mw = re.search(r'width="(\d+)"', content, re.I)
    mh = re.search(r'height="(\d+)"', content, re.I)
    if mw and mh:
        return int(mw.group(1)), int(mh.group(1))
    return CONFIG["width"], CONFIG["height"]


def fetch_source_icons() -> dict[str, dict]:
    names = CONFIG.get("icons", [])
    if not names:
        return {}
    out = {}
    missing = []
    for name in sorted(names):
        local_svg = FLUENT_DIR / f"{name}.svg"
        if local_svg.exists():
            content = local_svg.read_text(encoding="utf-8")
            m = re.search(r"<svg[^>]*>(.*)</svg>", content, re.S | re.I)
            body = m.group(1).strip() if m else content.strip()
            w, h = parse_svg_dims(content)
            out[name] = {
                "body": recolor_body(name, body),
                "width": w,
                "height": h,
            }
        else:
            missing.append(name)

    if missing:
        print(f"Aviso: {len(missing)} ícone(s) não encontrado(s) em {FLUENT_DIR}: {', '.join(missing[:10])}")
    return dict(sorted(out.items()))


def load_custom_icons() -> dict[str, dict]:
    out = {}
    if not CUSTOM_DIR.exists():
        return out
    for svg_file in sorted(CUSTOM_DIR.glob("*.svg")):
        content = svg_file.read_text(encoding="utf-8")
        m = re.search(r"<svg[^>]*>(.*)</svg>", content, re.S | re.I)
        body = m.group(1).strip() if m else content.strip()
        w, h = parse_svg_dims(content)
        name = svg_file.stem
        out[name] = {
            "body": namespace_ids(name, body),
            "width": w,
            "height": h,
        }
    return out


def categorize_icon(name: str, is_custom: bool = False) -> str:
    if re.search(r"^(whatsapp|apps|approvals-app|telegram|instagram|facebook|linkedin|youtube|github|discord|slack|teams)", name):
        return "apps"
    if re.search(r"^(agents|bot|cloud|code|laptop|phone-laptop|wifi|molecule|battery|bluetooth|usb|server|hard-drive|terminal|bug)", name):
        return "tecnologia"
    if re.search(r"^(lock-|shield|globe-shield|settings|toolbox)", name):
        return "seguranca"
    if re.search(r"^(chart-multiple|data-|database|gauge|poll|arrow-trending-lines|number-symbol-square|board)", name):
        return "dados"
    if re.search(r"^(building-\d+|building-government|building-multiple|library)", name):
        return "edificios"
    if re.search(r"^(person|people|guest|contact-card|building-people|org|checkbox-person|layer-diagonal-person|patient|scan-person|diversity)", name):
        return "usuarios"
    if re.search(r"^(hat-graduation|graduation-|school|chalkboard|backpack|microscope|flask|atom|ruler|pencil-ruler|book-stack|student|globe-book|video-class|online-course|teacher-board|raise-hand|quiz|homework|presentation|headset-class|e-book|group-study)", name):
        return "educacao"
    if re.search(r"^(document|clipboard|book|bookmark|notebook|receipt|text-bullet|drafts|folder|archive)", name):
        return "documentos"
    if re.search(r"^(alert|call|chat|comment|email|headphone|headset|mail|megaphone|mic|news|phone|question-circle|send|share|telephone|video|sms|voicemail|fax)", name):
        return "comunicacao"
    if re.search(r"^(arrow|chevron|building-home|globe|home|link|list|location|pin|search|table|filter|refresh|external-link|compass|map|menu|sidebar)", name):
        return "navegacao"
    if re.search(r"^(calendar|shifts)", name):
        return "calendario"
    if re.search(r"^(briefcase|building-store|certificate|coin-|stack-coins|gift|premium|reward|ribbon|savings|trophy|vault|wallet|pix|visa|mastercard|amex|hipercard|hiper|banesecard|elo|boleto|credit-card|card-exchange|invoice|refund|percent-circle|pos-terminal|bank|money|dollar|calculator|cart|shopping-bag|barcode|qr-code|tag)", name):
        return "financas"
    if re.search(r"^(camera|image|slide-text|play|pause|stop|volume-|music|film)", name):
        return "midia"
    if re.search(r"^(add-|attach|check|checkmark|circle-multiple|clock|close|content-view|copy|cut|delete|design-ideas|dismiss|download|edit|error|eye|fast-forward|flag|form|full-screen|heart|history|info|lightbulb|more-|options|paint-brush|paste|print|puzzle-piece|redo|save|scan-type|sign-in|sign-out|sort|star|text-edit-style|trash|undo|upload|warning|wrench|zoom-)", name):
        return "acoes"
    return "geral"


def load_fluent_original_icons() -> dict[str, dict]:
    out = {}
    if not FLUENT_DIR.exists():
        return out
    for svg_file in sorted(FLUENT_DIR.glob("*.svg")):
        content = svg_file.read_text(encoding="utf-8")
        m = re.search(r"<svg[^>]*>(.*)</svg>", content, re.S | re.I)
        body = m.group(1).strip() if m else content.strip()
        w, h = parse_svg_dims(content)
        name = svg_file.stem
        out[name] = {
            "category": categorize_icon(name),
            "body": namespace_ids(f"fc-{name}", body),
            "width": w,
            "height": h,
        }
    return out


TARGET_SIZES = (16, 20, 24, 28, 32, 48)


def ensure_all_sizes(icons: dict[str, dict], sizes: tuple[int, ...] = TARGET_SIZES) -> dict[str, dict]:
    """Garante que todo ícone base tenha variantes em 16, 20, 24, 28, 32 e 48px.

    Variantes nativas existentes são preservadas sem alteração; variantes ausentes
    são geradas por escala vetorial a partir do tamanho nativo mais próximo.
    """
    bases: dict[str, dict[int, dict]] = {}
    for name, info in icons.items():
        m = re.match(r"^(.+)-(\d+)$", name)
        if not m:
            continue
        base, sz = m.group(1), int(m.group(2))
        bases.setdefault(base, {})[sz] = info

    out = dict(icons)
    generated = 0
    for base, available in sorted(bases.items()):
        for target in sizes:
            key = f"{base}-{target}"
            if key in out:
                continue
            # Prefere o tamanho nativo mais próximo (desempate pelo maior detalhe)
            src_size = min(
                available.keys(),
                key=lambda s: (abs(s - target), -s),
            )
            src = available[src_size]
            scale = target / float(src["width"])
            scale_str = f"{scale:.6f}".rstrip("0").rstrip(".")
            body = namespace_ids(f"{base}-{target}", src["body"])
            out[key] = {
                "body": f'<g transform="scale({scale_str})">{body}</g>',
                "width": target,
                "height": target,
            }
            generated += 1

    print(f"Tamanhos padronizados: {generated} variante(s) gerada(s) ({len(bases)} bases × {len(sizes)} tamanhos)")
    return dict(sorted(out.items()))


def _pick_gradient_solid_color(grad_body: str) -> str:
    """Escolhe uma cor sólida representativa a partir dos <stop> de um gradiente."""
    stops = re.findall(r"<stop\b[^>]*>", grad_body, re.I)
    fallback = None
    for stop in stops:
        m_color = re.search(r'stop-color="([^"]+)"', stop, re.I)
        if not m_color:
            continue
        color = m_color.group(1).strip()
        if fallback is None:
            fallback = color
        m_op = re.search(r'stop-opacity="([^"]+)"', stop, re.I)
        if m_op:
            try:
                if float(m_op.group(1)) <= 0.05:
                    continue
            except ValueError:
                pass
        return color
    return fallback or PALETTE["primary"]


def flatten_to_solid(body: str) -> str:
    """Converte gradientes lineares/radiais em cores sólidas e remove <defs> de gradiente/filtro."""
    grad_map: dict[str, str] = {}
    for m in re.finditer(
        r'<(linearGradient|radialGradient)\b[^>]*\bid="([^"]+)"[^>]*>(.*?)</\1>',
        body,
        re.S | re.I,
    ):
        grad_map[m.group(2)] = _pick_gradient_solid_color(m.group(3))

    def replace_url(match: re.Match[str]) -> str:
        attr, ref_id = match.group(1), match.group(2)
        color = grad_map.get(ref_id, PALETTE["primary"])
        return f'{attr}="{color}"'

    out = re.sub(r'(fill|stroke)="url\(#([^)]+)\)"', replace_url, body)
    # Remove filtros (sombras/blur) e referências url(#...) residuais
    out = re.sub(r'\s*filter="url\(#[^)]+\)"', "", out)
    out = re.sub(
        r"<(linearGradient|radialGradient|filter)\b[^>]*>.*?</\1>",
        "",
        out,
        flags=re.S | re.I,
    )
    out = re.sub(
        r"<(linearGradient|radialGradient|filter)\b[^>]*/\s*>",
        "",
        out,
        flags=re.I,
    )
    # Remove <defs> vazios
    out = re.sub(r"<defs>\s*</defs>", "", out, flags=re.S | re.I)
    return out.strip()


def build_solid_icons(icons: dict[str, dict]) -> dict[str, dict]:
    """Gera a versão sólida (sem gradientes) de toda a biblioteca."""
    out = {}
    for name, info in sorted(icons.items()):
        out[name] = {
            "body": flatten_to_solid(info["body"]),
            "width": info["width"],
            "height": info["height"],
        }
    return out


def build_preview_html(
    prefix: str,
    icons: dict[str, dict],
    custom_names: set[str],
    palette: dict[str, str],
    colorido_icons: dict[str, dict] | None = None,
    solid_icons: dict[str, dict] | None = None,
) -> str:
    payload = {
        "name": LIBRARY_NAME,
        "version": VERSION,
        "prefix": prefix,
        "width": CONFIG["width"],
        "height": CONFIG["height"],
        "palette": palette,
        "icons": {
            name: {
                "origin": "custom" if name in custom_names else "fluent-color",
                "category": categorize_icon(name, name in custom_names),
                "body": icons[name]["body"],
                "width": icons[name]["width"],
                "height": icons[name]["height"],
            }
            for name in sorted(icons)
        },
        "solid": solid_icons or {},
        "colorido": colorido_icons or {},
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{LIBRARY_NAME} — v{VERSION}</title>
<style>
  :root {{
    --bg:#F5F4FA;
    --bg-radial:radial-gradient(circle at 12% 0%, rgba(118,68,200,.10), transparent 42%), radial-gradient(circle at 92% 6%, rgba(42,209,0,.08), transparent 36%);
    --card:#FFFFFF;
    --card-hover:#FCFBFF;
    --surface:#F1EEF8;
    --text:#171324;
    --muted:#635C78;
    --border:#E2DCEF;
    --accent-ui:#3E0E89;
    --accent-ui-hover:#2B0764;
    --accent-ui-soft:#EEE5FF;
    --accent-ui-text:#FCFCFC;
    --shadow-sm:0 1px 2px rgba(23,19,36,.04), 0 4px 12px rgba(23,19,36,.03);
    --shadow-md:0 10px 28px rgba(62,14,137,.12), 0 2px 6px rgba(23,19,36,.05);
    --ring:0 0 0 3px rgba(118,68,200,.22);
    --stage-bg:#F8F6FC;
    --glass:rgba(255,255,255,.86);
  }}
  body.dark {{
    --bg:#0B0913;
    --bg-radial:radial-gradient(circle at 12% 0%, rgba(118,68,200,.20), transparent 44%), radial-gradient(circle at 92% 8%, rgba(42,209,0,.10), transparent 38%);
    --card:#151221;
    --card-hover:#1B172B;
    --surface:#201B32;
    --text:#F6F4FB;
    --muted:#A79EC2;
    --border:#2E2745;
    --accent-ui:#8051D6;
    --accent-ui-hover:#956AE3;
    --accent-ui-soft:rgba(128,81,214,.20);
    --accent-ui-text:#FCFCFC;
    --shadow-sm:0 2px 10px rgba(0,0,0,.32);
    --shadow-md:0 14px 32px rgba(0,0,0,.50);
    --ring:0 0 0 3px rgba(149,106,227,.30);
    --stage-bg:#100D1A;
    --glass:rgba(21,18,33,.84);
  }}
  * {{ box-sizing:border-box; }}
  html {{ scroll-behavior:smooth; }}
  body {{
    margin:0;
    font-family:Inter,ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
    background:var(--bg);
    background-image:var(--bg-radial);
    background-attachment:fixed;
    color:var(--text);
    padding:20px 18px 48px;
    line-height:1.4;
    -webkit-font-smoothing:antialiased;
  }}
  .wrap {{ max-width:1240px; margin:0 auto; display:grid; gap:16px; }}
  .panel {{
    background:var(--card);
    border:1px solid var(--border);
    border-radius:18px;
    padding:16px 20px;
    box-shadow:var(--shadow-sm);
  }}
  /* Hero Header */
  header.hero {{
    display:flex;
    gap:16px;
    align-items:center;
    justify-content:space-between;
    flex-wrap:wrap;
    padding:20px 22px;
    background:linear-gradient(135deg, var(--card) 0%, var(--surface) 100%);
  }}
  .brand {{ display:flex; align-items:center; gap:14px; min-width:0; }}
  .brand-mark {{
    width:46px; height:46px; border-radius:14px;
    background:linear-gradient(135deg, #7644C8, #3E0E89);
    color:#FCFCFC;
    display:flex; align-items:center; justify-content:center;
    box-shadow:0 8px 20px rgba(62,14,137,.28);
    flex-shrink:0;
  }}
  h1 {{ margin:0; font-size:1.32rem; font-weight:700; letter-spacing:-.02em; display:flex; align-items:center; gap:8px; flex-wrap:wrap; }}
  .subtitle {{ margin:4px 0 0; color:var(--muted); font-size:.87rem; }}
  .hero-actions {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; }}
  .stat-pill {{
    display:inline-flex; align-items:center; gap:6px;
    padding:6px 11px; border-radius:999px;
    background:var(--card); border:1px solid var(--border);
    font-size:.78rem; font-weight:600; color:var(--muted);
  }}
  .stat-pill strong {{ color:var(--text); font-variant-numeric:tabular-nums; }}
  .stat-dot {{ width:7px; height:7px; border-radius:50%; background:#2AD100; display:inline-block; }}
  code {{
    font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
    background:var(--accent-ui-soft);
    color:var(--accent-ui);
    padding:2px 8px; border-radius:8px;
    font-size:.84em; font-weight:600;
  }}
  /* Buttons & Inputs */
  .row {{ display:flex; gap:8px; align-items:center; flex-wrap:wrap; }}
  .btn {{
    padding:7px 12px;
    border:1px solid var(--border);
    border-radius:10px;
    background:var(--surface);
    color:var(--text);
    cursor:pointer;
    font-size:.8rem;
    font-weight:500;
    display:inline-flex;
    align-items:center;
    gap:6px;
    transition:all .15s ease;
    white-space:nowrap;
  }}
  .btn:hover {{ border-color:var(--accent-ui); background:var(--card); transform:translateY(-1px); }}
  .btn:focus-visible {{ outline:none; box-shadow:var(--ring); }}
  .btn.primary {{
    background:var(--accent-ui);
    color:var(--accent-ui-text);
    border-color:transparent;
    box-shadow:0 3px 10px rgba(62,14,137,.22);
  }}
  .btn.primary:hover {{ background:var(--accent-ui-hover); }}
  .btn .cnt {{
    font-size:.7rem; opacity:.72; font-variant-numeric:tabular-nums;
    padding:1px 5px; border-radius:999px; background:rgba(128,128,128,.14);
  }}
  .btn.primary .cnt {{ background:rgba(255,255,255,.22); opacity:1; }}
  .btn.pill {{ border-radius:999px; padding:6px 11px; font-size:.78rem; }}
  .preset-dot {{ width:12px; height:12px; border-radius:50%; border:1px solid rgba(0,0,0,.12); display:inline-block; }}
  input[type="search"], input[type="text"] {{
    padding:9px 12px;
    border:1px solid var(--border);
    border-radius:11px;
    background:var(--stage-bg);
    color:var(--text);
    font-size:.86rem;
    transition:border-color .15s ease, box-shadow .15s ease;
  }}
  input[type="search"]:focus, input[type="text"]:focus {{
    outline:none; border-color:var(--accent-ui); box-shadow:var(--ring);
  }}
  input[type="range"] {{ accent-color:var(--accent-ui); cursor:pointer; }}
  /* Collapsible Customizer */
  details.panel summary {{
    list-style:none;
    cursor:pointer;
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:12px;
    flex-wrap:wrap;
    user-select:none;
  }}
  details.panel summary::-webkit-details-marker {{ display:none; }}
  .summary-title {{ display:flex; align-items:center; gap:9px; font-weight:700; font-size:.94rem; }}
  .chevron {{ transition:transform .2s ease; color:var(--muted); display:inline-flex; }}
  details[open] .chevron {{ transform:rotate(180deg); }}
  .customizer-body {{ margin-top:14px; padding-top:14px; border-top:1px solid var(--border); display:grid; gap:12px; }}
  .quick-bar {{
    display:flex; gap:10px; align-items:center; flex-wrap:wrap;
    padding:10px 12px; border-radius:12px;
    background:var(--stage-bg); border:1px solid var(--border);
  }}
  .customizer-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(160px,1fr)); gap:9px; }}
  .token-field {{
    background:var(--stage-bg);
    border:1px solid var(--border);
    border-radius:11px;
    padding:8px 9px;
    display:grid;
    gap:6px;
    transition:border-color .15s ease;
  }}
  .token-field:hover {{ border-color:var(--accent-ui); }}
  .token-field label {{ font-size:.74rem; color:var(--muted); font-weight:600; display:flex; justify-content:space-between; gap:4px; }}
  .token-field label span:last-child {{ font-family:ui-monospace,monospace; font-weight:400; opacity:.8; }}
  .color-input-wrap {{ display:flex; align-items:center; gap:7px; }}
  .color-input-wrap input[type="color"] {{
    width:30px; height:28px; border:1px solid var(--border); border-radius:8px;
    background:none; padding:2px; cursor:pointer; flex-shrink:0;
  }}
  .color-input-wrap input[type="text"] {{
    width:100%; padding:5px 7px; border-radius:8px;
    font-family:ui-monospace,monospace; font-size:.76rem; background:var(--card);
  }}
  /* Sticky Toolbar */
  .toolbar {{
    position:sticky;
    top:10px;
    z-index:25;
    background:var(--glass);
    backdrop-filter:blur(12px);
    -webkit-backdrop-filter:blur(12px);
    display:grid;
    gap:10px;
  }}
  .search-wrap {{ position:relative; flex:1; min-width:210px; }}
  .search-wrap svg {{ position:absolute; left:11px; top:50%; transform:translateY(-50%); color:var(--muted); pointer-events:none; }}
  .search-wrap input {{ width:100%; padding-left:36px; }}
  .style-tabs {{
    display:inline-flex; gap:4px; padding:4px;
    border-radius:12px; background:var(--stage-bg); border:1px solid var(--border);
    flex-wrap:wrap;
  }}
  .style-tab {{
    padding:7px 14px; border:none; border-radius:9px;
    background:transparent; color:var(--muted);
    font-size:.82rem; font-weight:600; cursor:pointer;
    display:inline-flex; align-items:center; gap:6px;
    transition:all .15s ease; white-space:nowrap;
  }}
  .style-tab:hover {{ color:var(--text); background:var(--surface); }}
  .style-tab.primary {{
    background:var(--accent-ui); color:var(--accent-ui-text);
    box-shadow:0 3px 10px rgba(62,14,137,.22);
  }}
  .style-tab .cnt {{
    font-size:.7rem; padding:1px 6px; border-radius:999px;
    background:rgba(128,128,128,.16); font-variant-numeric:tabular-nums;
  }}
  .style-tab.primary .cnt {{ background:rgba(255,255,255,.22); }}
  .filter-strip {{ display:flex; gap:6px; flex-wrap:wrap; align-items:center; }}
  .sub-toolbar {{
    display:flex; gap:10px; align-items:center; justify-content:space-between; flex-wrap:wrap;
    padding-top:10px; border-top:1px solid var(--border);
  }}
  .results-bar {{
    display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap;
    padding:0 4px; font-size:.8rem; color:var(--muted);
  }}
  /* Icon Grid & Cards */
  .grid {{ display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:12px; }}
  .card {{
    background:var(--card);
    border:1px solid var(--border);
    border-radius:16px;
    padding:10px 10px 12px;
    display:flex;
    flex-direction:column;
    align-items:center;
    gap:8px;
    cursor:pointer;
    color:var(--text);
    box-shadow:var(--shadow-sm);
    transition:transform .16s ease, border-color .16s ease, box-shadow .16s ease, background .16s ease;
    text-align:center;
    min-width:0;
  }}
  .card:hover {{
    border-color:var(--accent-ui);
    background:var(--card-hover);
    transform:translateY(-3px);
    box-shadow:var(--shadow-md);
  }}
  .card:focus-visible {{ outline:none; box-shadow:var(--ring); }}
  .stage {{
    width:100%;
    height:92px;
    border-radius:12px;
    border:1px solid var(--border);
    background:var(--stage-bg);
    display:flex;
    align-items:center;
    justify-content:center;
    transition:background .15s ease;
  }}
  .card .stage svg {{ transition:transform .18s ease; }}
  .card:hover .stage svg {{ transform:scale(1.12); }}
  .stage.light {{ background:#FCFCFC; border-color:#E7E2F2; }}
  .stage.dark {{ background:#0B0912; border-color:#262038; }}
  .stage.checker {{
    background-image:
      linear-gradient(45deg,rgba(128,128,128,.16) 25%,transparent 25%),
      linear-gradient(-45deg,rgba(128,128,128,.16) 25%,transparent 25%),
      linear-gradient(45deg,transparent 75%,rgba(128,128,128,.16) 75%),
      linear-gradient(-45deg,transparent 75%,rgba(128,128,128,.16) 75%);
    background-size:14px 14px;
    background-position:0 0,0 7px,7px -7px,-7px 0;
  }}
  .card-name {{
    width:100%;
    font-size:.76rem;
    font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
    font-weight:500;
    overflow:hidden;
    text-overflow:ellipsis;
    white-space:nowrap;
  }}
  .badge {{
    font-size:.68rem;
    padding:2px 8px;
    border-radius:999px;
    background:var(--surface);
    color:var(--muted);
    font-weight:500;
  }}
  .empty-state {{
    grid-column:1 / -1;
    text-align:center;
    padding:48px 20px;
    background:var(--card);
    border:1px dashed var(--border);
    border-radius:16px;
    color:var(--muted);
    font-size:.9rem;
  }}
  /* Modal */
  .modal-bg {{
    position:fixed; inset:0;
    background:rgba(10,7,18,.62);
    backdrop-filter:blur(6px);
    -webkit-backdrop-filter:blur(6px);
    display:none;
    align-items:center;
    justify-content:center;
    padding:16px;
    z-index:50;
  }}
  .modal-bg.open {{ display:flex; }}
  .modal {{
    background:var(--card);
    border:1px solid var(--border);
    border-radius:20px;
    max-width:600px;
    width:100%;
    padding:20px;
    display:grid;
    gap:14px;
    max-height:92vh;
    overflow:auto;
    box-shadow:0 24px 60px rgba(0,0,0,.38);
    animation:pop .16s ease;
  }}
  @keyframes pop {{ from {{ opacity:0; transform:scale(.96) translateY(6px); }} to {{ opacity:1; transform:scale(1) translateY(0); }} }}
  .modal-grid {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
  .scale-box {{
    border:1px solid var(--border);
    border-radius:12px;
    background:var(--stage-bg);
    padding:12px;
    display:flex;
    flex-direction:column;
    justify-content:space-between;
    gap:8px;
  }}
  .scale-icons {{ display:flex; align-items:flex-end; justify-content:space-between; gap:6px; }}
  .scale-labels {{ display:flex; justify-content:space-between; font-size:.68rem; color:var(--muted); font-family:ui-monospace,monospace; }}
  pre {{
    margin:0; padding:11px 12px; border-radius:12px;
    border:1px solid var(--border); background:var(--stage-bg);
    font-size:.74rem; font-family:ui-monospace,SFMono-Regular,Menlo,monospace;
    overflow:auto; max-height:150px; white-space:pre-wrap; word-break:break-all; color:var(--muted);
  }}
  /* Toast & Scroll top */
  #toast {{
    position:fixed; bottom:20px; right:20px;
    background:var(--accent-ui); color:var(--accent-ui-text);
    padding:10px 15px; border-radius:11px;
    font-size:.82rem; font-weight:600;
    box-shadow:var(--shadow-md);
    opacity:0; transform:translateY(10px);
    transition:all .2s ease; pointer-events:none; z-index:60;
  }}
  #toast.show {{ opacity:1; transform:translateY(0); }}
  #to-top {{
    position:fixed; bottom:20px; left:20px;
    width:40px; height:40px; border-radius:50%;
    border:1px solid var(--border);
    background:var(--card); color:var(--text);
    box-shadow:var(--shadow-md);
    cursor:pointer; font-size:1.05rem;
    opacity:0; pointer-events:none;
    transition:all .2s ease; z-index:40;
    display:flex; align-items:center; justify-content:center;
  }}
  #to-top.show {{ opacity:1; pointer-events:auto; }}
  #to-top:hover {{ border-color:var(--accent-ui); color:var(--accent-ui); }}
  footer {{ text-align:center; font-size:.78rem; color:var(--muted); padding:8px 0; }}
  @media (max-width:960px) {{
    .grid {{ grid-template-columns:repeat(3,minmax(0,1fr)); }}
  }}
  @media (max-width:640px) {{
    body {{ padding:12px 10px 40px; }}
    .panel {{ padding:14px; border-radius:14px; }}
    .toolbar {{ position:static; }}
    .grid {{ grid-template-columns:repeat(2,minmax(0,1fr)); gap:9px; }}
    .modal-grid {{ grid-template-columns:1fr; }}
    .filter-strip {{ flex-wrap:nowrap; overflow-x:auto; padding-bottom:4px; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header class="panel hero">
    <div class="brand">
      <div class="brand-mark" id="brand-mark" aria-hidden="true"></div>
      <div>
        <h1>{LIBRARY_NAME} <code id="header-version">v{VERSION}</code></h1>
        <p class="subtitle">Biblioteca personalizável baseada em Fluent UI System Color · prefixo <code id="header-prefix">{prefix}</code> · 100% offline</p>
      </div>
    </div>
    <div class="hero-actions">
      <span class="stat-pill"><span class="stat-dot"></span><strong id="hero-total">{len(icons)}</strong> ícones</span>
      <span class="stat-pill"><strong id="hero-colorido">{len(colorido_icons or {})}</strong> originais</span>
      <span class="stat-pill"><strong>6</strong> tamanhos</span>
      <button class="btn" id="toggle-theme" title="Alternar tema claro/escuro">
        <span id="theme-icon">🌙</span><span id="theme-label">Escuro</span>
      </button>
    </div>
  </header>

  <details class="panel" id="customizer-panel" open>
    <summary>
      <span class="summary-title">
        <span>🎨 Personalização de Cores e Prefixo</span>
        <span class="chevron">▾</span>
      </span>
      <div class="row" onclick="event.preventDefault(); event.stopPropagation();">
        <button class="btn pill" id="preset-default"><span class="preset-dot" style="background:linear-gradient(135deg,#3E0E89,#2AD100)"></span>Padrão</button>
        <button class="btn pill" id="preset-ocean"><span class="preset-dot" style="background:linear-gradient(135deg,#0B5CAD,#00C2B8)"></span>Oceano</button>
        <button class="btn pill" id="preset-solar"><span class="preset-dot" style="background:linear-gradient(135deg,#C2410C,#EAB308)"></span>Solar</button>
        <button class="btn pill" id="preset-forest"><span class="preset-dot" style="background:linear-gradient(135deg,#15803D,#0EA5E9)"></span>Floresta</button>
        <button class="btn pill" id="reset-palette">Restaurar</button>
        <button class="btn primary pill" id="export-palette">Exportar palette.json</button>
      </div>
    </summary>
    <div class="customizer-body">
      <div class="quick-bar">
        <span style="font-size:.8rem; font-weight:600; color:var(--text);">Gerador rápido:</span>
        <label class="row" style="font-size:.8rem; color:var(--muted);">
          Primária
          <input type="color" id="quick-primary" value="{palette['primary']}">
        </label>
        <label class="row" style="font-size:.8rem; color:var(--muted);">
          Destaque
          <input type="color" id="quick-accent" value="{palette['accent']}">
        </label>
        <button class="btn" id="apply-quick">Gerar tons automaticamente</button>
        <label class="row" style="font-size:.8rem; color:var(--muted); margin-left:auto;">
          Prefixo:
          <input type="text" id="prefix-input" value="{prefix}" style="width:155px; font-family:ui-monospace,monospace;">
        </label>
      </div>
      <div class="customizer-grid" id="token-grid"></div>
    </div>
  </details>

  <section class="panel toolbar">
    <div class="row" style="justify-content:space-between; gap:12px;">
      <div class="style-tabs" role="tablist" aria-label="Estilo dos ícones">
        <button class="style-tab primary style-btn" data-style="gradient" role="tab">Coloridos <span class="cnt">{len(icons)}</span></button>
        <button class="style-tab style-btn" data-style="solid" role="tab">Sólidos <span class="cnt">{len(solid_icons or {})}</span></button>
        <button class="style-tab style-btn" data-style="microsoft" role="tab">Microsoft <span class="cnt">{len(colorido_icons or {})}</span></button>
      </div>
      <div class="search-wrap">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
        <input id="q" type="search" placeholder="Filtrar ícone por nome (ex.: wallet, calendar, pdf, arrow)...">
      </div>
    </div>
    <div class="filter-strip" id="cat-filters">
      <button class="btn pill primary filter-btn" data-filter="all">Todos</button>
      <button class="btn pill filter-btn" data-filter="usuarios">Usuários</button>
      <button class="btn pill filter-btn" data-filter="documentos">Documentos</button>
      <button class="btn pill filter-btn" data-filter="comunicacao">Comunicação</button>
      <button class="btn pill filter-btn" data-filter="navegacao">Navegação</button>
      <button class="btn pill filter-btn" data-filter="acoes">Ações/UI</button>
      <button class="btn pill filter-btn" data-filter="calendario">Calendário</button>
      <button class="btn pill filter-btn" data-filter="financas">Finanças</button>
      <button class="btn pill filter-btn" data-filter="midia">Mídia</button>
      <button class="btn pill filter-btn" data-filter="dados">Dados</button>
      <button class="btn pill filter-btn" data-filter="seguranca">Segurança</button>
      <button class="btn pill filter-btn" data-filter="tecnologia">Tecnologia</button>
      <button class="btn pill filter-btn" data-filter="apps">Apps</button>
      <button class="btn pill filter-btn" data-filter="edificios">Edifícios</button>
      <button class="btn pill filter-btn" data-filter="educacao">Educação</button>
      <button class="btn pill filter-btn" data-filter="geral">Geral</button>
    </div>
    <div class="sub-toolbar">
      <div class="filter-strip">
        <span style="font-size:.78rem; color:var(--muted); font-weight:600;">Dimensão:</span>
        <button class="btn pill primary dim-btn" data-dim="all">Todas</button>
        <button class="btn pill dim-btn" data-dim="16">16px</button>
        <button class="btn pill dim-btn" data-dim="20">20px</button>
        <button class="btn pill dim-btn" data-dim="24">24px</button>
        <button class="btn pill dim-btn" data-dim="28">28px</button>
        <button class="btn pill dim-btn" data-dim="32">32px</button>
        <button class="btn pill dim-btn" data-dim="48">48px</button>
      </div>
      <div class="row">
        <label class="row" style="font-size:.78rem; color:var(--muted); font-weight:600;">
          Zoom
          <input type="range" id="size-range" min="16" max="72" step="2" value="40" style="width:92px;">
          <span id="size-val" style="font-family:ui-monospace,monospace; min-width:34px; color:var(--text);">Real</span>
        </label>
        <button class="btn pill primary" id="size-native" title="Exibir cada ícone em seu tamanho real (16px a 48px)">Real</button>
        <div class="row" style="gap:4px;">
          <button class="btn pill primary stage-btn" data-stage="auto">Auto</button>
          <button class="btn pill stage-btn" data-stage="light">Claro</button>
          <button class="btn pill stage-btn" data-stage="dark">Escuro</button>
          <button class="btn pill stage-btn" data-stage="checker">Grade</button>
        </div>
      </div>
    </div>
  </section>

  <div class="results-bar">
    <span id="stat-label">{len(icons)} ícones</span>
    <span>Clique em um ícone para inspecionar escalas, copiar <code>&lt;f-icon&gt;</code> ou baixar <code>.svg</code></span>
  </div>

  <main class="grid" id="grid"></main>

  <footer>
    <strong>{LIBRARY_NAME}</strong> v{VERSION} · Baseado em <strong>microsoft/fluentui-system-icons</strong> (MIT) · Clique em qualquer ícone para exportar
  </footer>
</div>

<button id="to-top" title="Voltar ao topo" aria-label="Voltar ao topo">↑</button>

<div class="modal-bg" id="modal">
  <div class="modal">
    <div class="row" style="justify-content:space-between; align-items:flex-start;">
      <div>
        <strong id="m-name" style="font-size:1.02rem; font-family:ui-monospace,monospace;"></strong>
        <div id="m-slug" style="font-size:.78rem; color:var(--muted); font-family:ui-monospace,monospace; margin-top:2px;"></div>
      </div>
      <button class="btn pill" id="m-close">Fechar ✕</button>
    </div>
    <div class="modal-grid">
      <div class="stage" id="m-preview" style="height:136px;"></div>
      <div class="scale-box">
        <span style="font-size:.74rem; font-weight:600; color:var(--muted);">Escalas de referência</span>
        <div class="scale-icons" id="m-scales"></div>
        <div class="scale-labels"><span>16</span><span>20</span><span>24</span><span>32</span><span>48px</span></div>
      </div>
    </div>
    <div style="display:grid; gap:6px;">
      <span style="font-size:.76rem; font-weight:600; color:var(--muted);">Snippet <code>&lt;f-icon&gt;</code></span>
      <div class="row" style="justify-content:space-between;">
        <code id="m-ficon" style="flex:1; overflow:auto; padding:9px 11px;"></code>
        <button class="btn primary" id="m-copy-ficon">Copiar</button>
      </div>
    </div>
    <div style="display:grid; gap:6px;">
      <div class="row" style="justify-content:space-between;">
        <span style="font-size:.76rem; font-weight:600; color:var(--muted);" id="m-svg-label">SVG inline</span>
        <div class="row">
          <button class="btn pill" id="m-copy-svg">Copiar SVG</button>
          <button class="btn pill" id="m-dl-svg">Baixar .svg</button>
        </div>
      </div>
      <pre id="m-svg-code"></pre>
    </div>
  </div>
</div>
<div id="toast"></div>

<script>
  const DATA = {data_json};
  const BASE_PALETTE = {{ ...DATA.palette }};
  let currentPalette = {{ ...DATA.palette }};
  let currentPrefix = DATA.prefix;
  let state = {{ q: '', filter: 'all', dim: 'all', style: 'gradient', size: 40, sizeMode: 'native', stage: 'auto' }};
  let activeName = null;
  let activeMode = 'recolor';
  let uid = 0;

  const PRESETS = {{
    default: {{ ...BASE_PALETTE }},
    ocean: {{ primary_dark:'#073568', primary:'#0B5CAD', primary_mid:'#2B82D9', primary_light:'#A9D2FC', accent_dark:'#005B56', accent:'#00C2B8', accent_light:'#89F2EC', danger:'#F83F54', danger_dark:'#CA2134', neutral:'#FCFCFC' }},
    solar: {{ primary_dark:'#7C2D12', primary:'#C2410C', primary_mid:'#EA580C', primary_light:'#FECBA1', accent_dark:'#854D0E', accent:'#EAB308', accent_light:'#FDE98A', danger:'#F83F54', danger_dark:'#CA2134', neutral:'#FCFCFC' }},
    forest: {{ primary_dark:'#14532D', primary:'#15803D', primary_mid:'#22C55E', primary_light:'#B2F5CA', accent_dark:'#075985', accent:'#0EA5E9', accent_light:'#9DE0FC', danger:'#F83F54', danger_dark:'#CA2134', neutral:'#FCFCFC' }}
  }};

  const TOKEN_LABELS = {{
    primary_dark:'Prim. escura',
    primary:'Primária',
    primary_mid:'Prim. média',
    primary_light:'Prim. clara',
    accent_dark:'Dest. escura',
    accent:'Destaque',
    accent_light:'Dest. clara',
    danger:'Exclusão',
    danger_dark:'Exclusão escura',
    neutral:'Neutro / Branco'
  }};

  const CAT_LABELS = {{
    usuarios:'usuários', documentos:'documentos', comunicacao:'comunicação', navegacao:'navegação',
    acoes:'ações/ui', calendario:'calendário', financas:'finanças', midia:'mídia', dados:'dados',
    seguranca:'segurança', tecnologia:'tecnologia', apps:'apps', edificios:'edifícios', educacao:'educação', geral:'geral'
  }};

  function hexToHsl(hex) {{
    let h = hex.replace('#','');
    if (h.length === 3) h = h.split('').map(c=>c+c).join('');
    const r = parseInt(h.slice(0,2),16)/255, g = parseInt(h.slice(2,4),16)/255, b = parseInt(h.slice(4,6),16)/255;
    const max = Math.max(r,g,b), min = Math.min(r,g,b), l = (max+min)/2;
    let hue = 0, s = 0;
    if (max !== min) {{
      const d = max - min;
      s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
      if (max === r) hue = (g - b) / d + (g < b ? 6 : 0);
      else if (max === g) hue = (b - r) / d + 2;
      else hue = (r - g) / d + 4;
      hue /= 6;
    }}
    return [hue*360, s*100, l*100];
  }}

  function hslToHex(h, s, l) {{
    s /= 100; l /= 100;
    const k = n => (n + h/30) % 12;
    const a = s * Math.min(l, 1 - l);
    const f = n => Math.round(255 * (l - a * Math.max(-1, Math.min(k(n)-3, Math.min(9-k(n), 1))))).toString(16).padStart(2,'0');
    return ('#' + f(0) + f(8) + f(4)).toUpperCase();
  }}

  function recolorBody(body) {{
    const map = {{}};
    for (const [token, baseHex] of Object.entries(BASE_PALETTE)) {{
      map[baseHex.toLowerCase()] = currentPalette[token] || baseHex;
    }}
    return body.replace(/(stop-color|fill|stroke)="(#[0-9a-fA-F]{{3,6}})"/g, (_, attr, hex) => {{
      const next = map[hex.toLowerCase()];
      return `${{attr}}="${{next || hex}}"`;
    }});
  }}

  function getIconSource(name, mode='recolor') {{
    if (mode === 'colorido') return DATA.colorido[name];
    if (mode === 'solid' || (mode === 'recolor' && state.style === 'solid')) return DATA.solid[name] || DATA.icons[name];
    return DATA.icons[name];
  }}

  function renderSvg(name, size, suffix='', mode='recolor') {{
    const icon = getIconSource(name, mode);
    let body = mode === 'colorido' ? icon.body : recolorBody(icon.body);
    if (suffix) {{
      const ids = [...new Set([...body.matchAll(/id="([^"]+)"/g)].map(m => m[1]))].sort((a,b) => b.length-a.length);
      for (const id of ids) {{
        body = body.replaceAll(`id="${{id}}"`, `id="${{id}}-${{suffix}}"`).replaceAll(`url(#${{id}})`, `url(#${{id}}-${{suffix}})`);
      }}
    }}
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${{icon.width}} ${{icon.height}}" width="${{size}}" height="${{size}}">${{body}}</svg>`;
  }}

  function toast(msg) {{
    const t = document.getElementById('toast');
    t.textContent = msg; t.classList.add('show');
    clearTimeout(window.__tt); window.__tt = setTimeout(() => t.classList.remove('show'), 1700);
  }}

  function copy(text, msg) {{
    if (navigator.clipboard?.writeText) {{
      navigator.clipboard.writeText(text).then(() => toast(msg)).catch(() => fallbackCopy(text, msg));
    }} else {{
      fallbackCopy(text, msg);
    }}
  }}
  function fallbackCopy(text, msg) {{
    const ta = document.createElement('textarea');
    ta.value = text; document.body.appendChild(ta); ta.select();
    document.execCommand('copy'); ta.remove(); toast(msg);
  }}

  function getActiveMap() {{
    if (state.style === 'microsoft') return DATA.colorido || {{}};
    return DATA.icons;
  }}

  function updateCategoryCounts() {{
    const map = getActiveMap();
    const counts = {{ all: Object.keys(map).length }};
    for (const info of Object.values(map)) {{
      const cat = info.category || 'geral';
      counts[cat] = (counts[cat] || 0) + 1;
    }}
    document.querySelectorAll('.filter-btn').forEach(btn => {{
      const key = btn.dataset.filter;
      const base = btn.dataset.label || btn.textContent.trim();
      btn.dataset.label = base;
      const c = counts[key] || 0;
      btn.innerHTML = `${{base}} <span class="cnt">${{c}}</span>`;
    }});
  }}

  function renderTokenFields() {{
    const grid = document.getElementById('token-grid');
    grid.innerHTML = Object.entries(currentPalette).map(([token, hex]) => `
      <div class="token-field">
        <label><span>${{TOKEN_LABELS[token] || token}}</span><span>${{token}}</span></label>
        <div class="color-input-wrap">
          <input type="color" data-token="${{token}}" value="${{hex}}">
          <input type="text" data-token-hex="${{token}}" value="${{hex}}">
        </div>
      </div>
    `).join('');
    grid.querySelectorAll('input[type="color"]').forEach(inp => {{
      inp.addEventListener('input', e => {{
        const tok = e.target.dataset.token;
        const val = e.target.value.toUpperCase();
        currentPalette[tok] = val;
        grid.querySelector(`input[data-token-hex="${{tok}}"]`).value = val;
        if (tok === 'primary') document.getElementById('quick-primary').value = val;
        if (tok === 'accent') document.getElementById('quick-accent').value = val;
        renderGrid(); if (activeName) openModal(activeName, activeMode);
      }});
    }});
    grid.querySelectorAll('input[type="text"]').forEach(inp => {{
      inp.addEventListener('input', e => {{
        const tok = e.target.dataset.tokenHex;
        const val = e.target.value.trim().toUpperCase();
        if (/^#[0-9A-F]{{6}}$/.test(val)) {{
          currentPalette[tok] = val;
          grid.querySelector(`input[data-token="${{tok}}"]`).value = val;
          renderGrid(); if (activeName) openModal(activeName, activeMode);
        }}
      }});
    }});
  }}

  function matchesDim(icon) {{
    return state.dim === 'all' || String(icon.width) === state.dim;
  }}

  function renderGrid() {{
    const cls = state.stage === 'auto' ? '' : state.stage;
    const gridEl = document.getElementById('grid');
    if (state.style === 'microsoft') {{
      const allMicrosoft = Object.keys(DATA.colorido || {{}}).sort();
      const names = allMicrosoft.filter(n =>
        n.includes(state.q) &&
        (state.filter === 'all' || (DATA.colorido[n].category || 'geral') === state.filter) &&
        matchesDim(DATA.colorido[n])
      );
      document.getElementById('stat-label').textContent = `Exibindo ${{names.length}} de ${{allMicrosoft.length}} ícones (Microsoft original)`;
      if (!names.length) {{
        gridEl.innerHTML = `<div class="empty-state">Nenhum ícone encontrado para o filtro atual.</div>`;
        return;
      }}
      gridEl.innerHTML = names.map(name => {{
        const info = DATA.colorido[name];
        const cat = info.category || 'geral';
        const label = CAT_LABELS[cat] || cat;
        const displaySize = state.sizeMode === 'native' ? (info.width || 24) : state.size;
        return `<button class="card" data-name="${{name}}" data-mode="colorido">
          <div class="stage ${{cls}}">${{renderSvg(name, displaySize, 'fc'+(++uid), 'colorido')}}</div>
          <span class="card-name" title="${{name}}">${{name}}</span>
          <span class="badge">${{label}} · ${{info.width}}px</span>
        </button>`;
      }}).join('');
      gridEl.querySelectorAll('.card').forEach(c => c.addEventListener('click', () => openModal(c.dataset.name, c.dataset.mode)));
      return;
    }}
    const allNames = Object.keys(DATA.icons).sort();
    const names = allNames.filter(n =>
      n.includes(state.q) &&
      (state.filter === 'all' || DATA.icons[n].category === state.filter) &&
      matchesDim(DATA.icons[n])
    );
    const styleTag = state.style === 'solid' ? ' (Sólidos)' : ' (Coloridos)';
    document.getElementById('stat-label').textContent = `Exibindo ${{names.length}} de ${{allNames.length}} ícones${{styleTag}}`;
    if (!names.length) {{
      gridEl.innerHTML = `<div class="empty-state">Nenhum ícone encontrado para o filtro atual.</div>`;
      return;
    }}
    gridEl.innerHTML = names.map(name => {{
      const icon = DATA.icons[name];
      const label = CAT_LABELS[icon.category] || icon.category;
      const mode = state.style === 'solid' ? 'solid' : 'recolor';
      const displaySize = state.sizeMode === 'native' ? (icon.width || 24) : state.size;
      return `<button class="card" data-name="${{name}}" data-mode="${{mode}}">
        <div class="stage ${{cls}}">${{renderSvg(name, displaySize, 'g'+(++uid), mode)}}</div>
        <span class="card-name" title="${{name}}">${{name}}</span>
        <span class="badge">${{label}}${{state.style === 'solid' ? ' · sólido' : ''}}</span>
      </button>`;
    }}).join('');
    gridEl.querySelectorAll('.card').forEach(c => c.addEventListener('click', () => openModal(c.dataset.name, c.dataset.mode)));
  }}

  function openModal(name, mode='recolor') {{
    activeName = name;
    activeMode = mode === 'colorido' || state.style === 'microsoft'
      ? 'colorido'
      : (state.style === 'solid' ? 'solid' : 'recolor');
    const icon = getIconSource(name, activeMode);
    const slug = activeMode === 'colorido' ? `microsoft:${{name}}` : `${{currentPrefix}}:${{name}}`;
    const styleNote = activeMode === 'solid' ? ' · sólido (use dist/icons-solid.js)' : '';
    document.getElementById('m-name').textContent = name;
    document.getElementById('m-slug').textContent = `${{slug}} · ${{icon.width}}×${{icon.height}}px${{styleNote}}`;
    document.getElementById('m-preview').className = 'stage ' + (state.stage === 'auto' ? '' : state.stage);
    document.getElementById('m-preview').innerHTML = renderSvg(name, 88, 'm'+(++uid), activeMode);
    document.getElementById('m-scales').innerHTML = [16,20,24,32,48].map(sz => renderSvg(name, sz, `sc${{sz}}-${{++uid}}`, activeMode)).join('');
    document.getElementById('m-ficon').textContent = `<f-icon name="${{name}}" size="${{icon.width}}"></f-icon>`;
    document.getElementById('m-svg-label').textContent = activeMode === 'colorido'
      ? 'SVG original (Microsoft Fluent System Icons)'
      : (activeMode === 'solid'
        ? `SVG sólido (${{icon.width}}×${{icon.height}} sem gradientes)`
        : `SVG colorido (${{icon.width}}×${{icon.height}} com cores atuais)`);
    document.getElementById('m-svg-code').textContent = renderSvg(name, icon.width, '', activeMode);
    document.getElementById('modal').classList.add('open');
  }}

  document.getElementById('q').addEventListener('input', e => {{ state.q = e.target.value.trim().toLowerCase(); renderGrid(); }});
  document.getElementById('prefix-input').addEventListener('input', e => {{
    currentPrefix = e.target.value.trim() || 'custom-color';
    document.getElementById('header-prefix').textContent = currentPrefix;
    if (activeName) openModal(activeName, activeMode);
  }});
  document.getElementById('size-range').addEventListener('input', e => {{
    state.sizeMode = 'fixed';
    state.size = Number(e.target.value);
    document.getElementById('size-val').textContent = state.size + 'px';
    document.getElementById('size-native').classList.remove('primary');
    renderGrid();
  }});
  document.getElementById('size-native').addEventListener('click', () => {{
    state.sizeMode = 'native';
    document.getElementById('size-val').textContent = 'Real';
    document.getElementById('size-native').classList.add('primary');
    renderGrid();
  }});
  document.querySelectorAll('.filter-btn').forEach(b => b.addEventListener('click', () => {{
    state.filter = b.dataset.filter;
    document.querySelectorAll('.filter-btn').forEach(x => x.classList.toggle('primary', x === b));
    renderGrid();
  }}));
  document.querySelectorAll('.dim-btn').forEach(b => b.addEventListener('click', () => {{
    state.dim = b.dataset.dim;
    document.querySelectorAll('.dim-btn').forEach(x => x.classList.toggle('primary', x === b));
    renderGrid();
  }}));
  document.querySelectorAll('.style-btn').forEach(b => b.addEventListener('click', () => {{
    state.style = b.dataset.style;
    document.querySelectorAll('.style-btn').forEach(x => x.classList.toggle('primary', x === b));
    updateCategoryCounts();
    renderGrid();
    if (activeName) {{
      const existsInNew = state.style === 'microsoft' ? Boolean(DATA.colorido[activeName]) : Boolean(DATA.icons[activeName]);
      if (existsInNew) openModal(activeName, state.style === 'microsoft' ? 'colorido' : (state.style === 'solid' ? 'solid' : 'recolor'));
      else closeModal();
    }}
  }}));
  document.querySelectorAll('.stage-btn').forEach(b => b.addEventListener('click', () => {{
    state.stage = b.dataset.stage;
    document.querySelectorAll('.stage-btn').forEach(x => x.classList.toggle('primary', x === b));
    renderGrid(); if (activeName) openModal(activeName, activeMode);
  }}));
  document.getElementById('toggle-theme').addEventListener('click', () => {{
    const isDark = document.body.classList.toggle('dark');
    document.getElementById('theme-icon').textContent = isDark ? '☀️' : '🌙';
    document.getElementById('theme-label').textContent = isDark ? 'Claro' : 'Escuro';
  }});
  document.getElementById('apply-quick').addEventListener('click', () => {{
    const [ph, ps, pl] = hexToHsl(document.getElementById('quick-primary').value);
    const [ah, as, al] = hexToHsl(document.getElementById('quick-accent').value);
    currentPalette.primary_dark = hslToHex(ph, Math.min(100, ps+8), Math.max(12, pl-14));
    currentPalette.primary = hslToHex(ph, ps, pl);
    currentPalette.primary_mid = hslToHex(ph, Math.max(20, ps-10), Math.min(64, pl+18));
    currentPalette.primary_light = hslToHex(ph, Math.max(22, ps-6), Math.min(86, pl+44));
    currentPalette.accent_dark = hslToHex(ah, as, Math.max(14, al-18));
    currentPalette.accent = hslToHex(ah, as, al);
    currentPalette.accent_light = hslToHex(ah, Math.max(30, as-8), Math.min(82, al+26));
    renderTokenFields(); renderGrid(); toast('Paleta atualizada!');
  }});
  document.getElementById('preset-default').addEventListener('click', () => {{ currentPalette = {{...PRESETS.default}}; renderTokenFields(); renderGrid(); toast('Preset: Padrão'); }});
  document.getElementById('preset-ocean').addEventListener('click', () => {{ currentPalette = {{...PRESETS.ocean}}; renderTokenFields(); renderGrid(); toast('Preset: Oceano'); }});
  document.getElementById('preset-solar').addEventListener('click', () => {{ currentPalette = {{...PRESETS.solar}}; renderTokenFields(); renderGrid(); toast('Preset: Solar'); }});
  document.getElementById('preset-forest').addEventListener('click', () => {{ currentPalette = {{...PRESETS.forest}}; renderTokenFields(); renderGrid(); toast('Preset: Floresta'); }});
  document.getElementById('reset-palette').addEventListener('click', () => {{ currentPalette = {{...BASE_PALETTE}}; renderTokenFields(); renderGrid(); toast('Paleta restaurada'); }});
  document.getElementById('export-palette').addEventListener('click', () => {{
    const blob = new Blob([JSON.stringify(currentPalette, null, 2) + '\\n'], {{type:'application/json'}});
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'palette.json'; a.click(); URL.revokeObjectURL(a.href);
    toast('palette.json exportado!');
  }});
  const closeModal = () => {{ document.getElementById('modal').classList.remove('open'); activeName = null; }};
  document.getElementById('m-close').addEventListener('click', closeModal);
  document.getElementById('modal').addEventListener('click', e => {{ if (e.target.id === 'modal') closeModal(); }});
  document.addEventListener('keydown', e => {{ if (e.key === 'Escape') closeModal(); }});
  document.getElementById('m-copy-ficon').addEventListener('click', () => copy(document.getElementById('m-ficon').textContent, 'Snippet <f-icon> copiado!'));
  document.getElementById('m-copy-svg').addEventListener('click', () => {{
    const icon = getIconSource(activeName, activeMode);
    copy(renderSvg(activeName, icon.width, '', activeMode), 'SVG copiado!');
  }});
  document.getElementById('m-dl-svg').addEventListener('click', () => {{
    const icon = getIconSource(activeName, activeMode);
    const blob = new Blob([renderSvg(activeName, icon.width, '', activeMode)], {{type:'image/svg+xml'}});
    const fname = activeMode === 'solid' ? `${{activeName}}-solid.svg` : `${{activeName}}.svg`;
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = fname; a.click(); URL.revokeObjectURL(a.href);
    toast(`Baixado: ${{fname}}`);
  }});

  const toTop = document.getElementById('to-top');
  window.addEventListener('scroll', () => toTop.classList.toggle('show', window.scrollY > 360));
  toTop.addEventListener('click', () => window.scrollTo({{ top: 0, behavior: 'smooth' }}));

  const brandIcon = DATA.icons['apps-24'] ? 'apps-24' : Object.keys(DATA.icons)[0];
  if (brandIcon) document.getElementById('brand-mark').innerHTML = renderSvg(brandIcon, 24, 'brand', 'recolor');
  updateCategoryCounts();
  renderTokenFields();
  renderGrid();
</script>
</body>
</html>
"""


def build_runtime_js(runtime_data: dict, variant: str = "gradient") -> str:
    label = "sólido (sem gradientes)" if variant == "solid" else "gradiente"
    return (
        f"/* {LIBRARY_NAME} v{VERSION} [{label}] — Web Component nativo <f-icon> (zero dependências) */\n"
        "(() => {\n"
        f"  const DATA = {json.dumps(runtime_data, ensure_ascii=False)};\n"
        "  const BASE_PALETTE = Object.assign({}, DATA.palette);\n"
        "  let currentPalette = Object.assign({}, DATA.palette);\n"
        "  let uid = 0;\n"
        "  const instances = new Set();\n"
        "\n"
        "  function normalizeName(raw) {\n"
        "    if (!raw) return '';\n"
        "    const s = String(raw).trim();\n"
        "    return s.includes(':') ? s.split(':').pop() : s;\n"
        "  }\n"
        "\n"
        "  function recolorBody(body, palette) {\n"
        "    const map = {};\n"
        "    for (const key in BASE_PALETTE) {\n"
        "      map[BASE_PALETTE[key].toLowerCase()] = palette[key] || BASE_PALETTE[key];\n"
        "    }\n"
        "    return body.replace(/(stop-color|fill|stroke)=\"(#[0-9a-fA-F]{3,6})\"/g, (_, attr, hex) => {\n"
        "      const next = map[hex.toLowerCase()];\n"
        "      return attr + '=\"' + (next || hex) + '\"';\n"
        "    });\n"
        "  }\n"
        "\n"
        "  function namespaceBody(body, suffix) {\n"
        "    const ids = Array.from(new Set((body.match(/id=\"([^\"]+)\"/g) || []).map(m => m.slice(4, -1))))\n"
        "      .sort((a, b) => b.length - a.length);\n"
        "    let out = body;\n"
        "    for (const id of ids) {\n"
        "      out = out.split('id=\"' + id + '\"').join('id=\"' + id + '-' + suffix + '\"');\n"
        "      out = out.split('url(#' + id + ')').join('url(#' + id + '-' + suffix + ')');\n"
        "    }\n"
        "    return out;\n"
        "  }\n"
        "\n"
        "  function render(name, opts) {\n"
        "    const key = normalizeName(name);\n"
        "    const icon = DATA.icons[key];\n"
        "    if (!icon) return '';\n"
        "    const o = opts || {};\n"
        "    const palette = o.palette ? Object.assign({}, currentPalette, o.palette) : currentPalette;\n"
        "    const sizeAttr = o.size != null && o.size !== ''\n"
        "      ? (typeof o.size === 'number' || /^\\d+$/.test(String(o.size)) ? o.size + 'px' : String(o.size))\n"
        "      : '1em';\n"
        "    const suffix = o.unique === false ? '' : ('fi' + (++uid));\n"
        "    let body = recolorBody(icon.body, palette);\n"
        "    if (suffix) body = namespaceBody(body, suffix);\n"
        "    const labelAttr = o.label ? ' role=\"img\" aria-label=\"' + String(o.label).replace(/\"/g, '&quot;') + '\"' : ' aria-hidden=\"true\"';\n"
        "    return '<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 ' + icon.width + ' ' + icon.height + '\"' +\n"
        "      ' width=\"' + sizeAttr + '\" height=\"' + sizeAttr + '\" style=\"display:block;flex-shrink:0;\"' + labelAttr + '>' +\n"
        "      body + '</svg>';\n"
        "  }\n"
        "\n"
        "  function mount(root) {\n"
        "    const scope = root || document;\n"
        "    scope.querySelectorAll('[data-icon]').forEach(el => {\n"
        "      const svg = render(el.getAttribute('data-icon'), {\n"
        "        size: el.getAttribute('data-size'),\n"
        "        label: el.getAttribute('aria-label'),\n"
        "      });\n"
        "      if (svg) el.innerHTML = svg;\n"
        "    });\n"
        "  }\n"
        "\n"
        "  function refreshAll() {\n"
        "    instances.forEach(el => el._render());\n"
        "    if (typeof document !== 'undefined') mount(document);\n"
        "  }\n"
        "\n"
        "  if (typeof HTMLElement !== 'undefined' && typeof customElements !== 'undefined' && !customElements.get('f-icon')) {\n"
        "    class FIconElement extends HTMLElement {\n"
        "      static get observedAttributes() { return ['name', 'size', 'aria-label']; }\n"
        "      connectedCallback() {\n"
        "        instances.add(this);\n"
        "        this.style.display = this.style.display || 'inline-flex';\n"
        "        this.style.alignItems = this.style.alignItems || 'center';\n"
        "        this.style.justifyContent = this.style.justifyContent || 'center';\n"
        "        this.style.verticalAlign = this.style.verticalAlign || 'middle';\n"
        "        this.style.lineHeight = '0';\n"
        "        this._render();\n"
        "      }\n"
        "      disconnectedCallback() { instances.delete(this); }\n"
        "      attributeChangedCallback() { if (this.isConnected) this._render(); }\n"
        "      _render() {\n"
        "        const name = this.getAttribute('name');\n"
        "        if (!name) { this.innerHTML = ''; return; }\n"
        "        this.innerHTML = render(name, {\n"
        "          size: this.getAttribute('size'),\n"
        "          label: this.getAttribute('aria-label'),\n"
        "        });\n"
        "      }\n"
        "    }\n"
        "    customElements.define('f-icon', FIconElement);\n"
        "  }\n"
        "\n"
        "  window.FIconLibrary = {\n"
        "    prefix: DATA.prefix,\n"
        "    count: Object.keys(DATA.icons).length,\n"
        "    render,\n"
        "    mount,\n"
        "    list: () => Object.keys(DATA.icons).sort(),\n"
        "    has: name => Boolean(DATA.icons[normalizeName(name)]),\n"
        "    getPalette: () => Object.assign({}, currentPalette),\n"
        "    setPalette(overrides) {\n"
        "      currentPalette = Object.assign({}, currentPalette, overrides || {});\n"
        "      refreshAll();\n"
        "      return Object.assign({}, currentPalette);\n"
        "    },\n"
        "    resetPalette() {\n"
        "      currentPalette = Object.assign({}, BASE_PALETTE);\n"
        "      refreshAll();\n"
        "      return Object.assign({}, currentPalette);\n"
        "    },\n"
        "  };\n"
        "\n"
        "  if (typeof document !== 'undefined') {\n"
        "    if (document.readyState === 'loading') {\n"
        "      document.addEventListener('DOMContentLoaded', () => mount(document));\n"
        "    } else {\n"
        "      mount(document);\n"
        "    }\n"
        "  }\n"
        "})();\n"
    )


def main() -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    icons = fetch_source_icons()
    custom_icons = load_custom_icons()
    custom_bases = {re.sub(r"-\d+$", "", k) for k in custom_icons}
    icons = {k: v for k, v in icons.items() if re.sub(r"-\d+$", "", k) not in custom_bases}
    icons.update(custom_icons)
    icons = ensure_all_sizes(icons)
    solid_icons = build_solid_icons(icons)
    colorido_icons = load_fluent_original_icons()

    collection = {
        "name": LIBRARY_NAME,
        "version": VERSION,
        "prefix": CONFIG["prefix"],
        "width": CONFIG["width"],
        "height": CONFIG["height"],
        "icons": icons,
    }
    solid_collection = {
        "name": LIBRARY_NAME,
        "version": VERSION,
        "prefix": CONFIG["prefix"],
        "variant": "solid",
        "width": CONFIG["width"],
        "height": CONFIG["height"],
        "icons": solid_icons,
    }

    (DIST_DIR / "icons.json").write_text(
        json.dumps(collection, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (DIST_DIR / "icons-solid.json").write_text(
        json.dumps(solid_collection, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    runtime_data = {
        "name": LIBRARY_NAME,
        "version": VERSION,
        "prefix": CONFIG["prefix"],
        "width": CONFIG["width"],
        "height": CONFIG["height"],
        "palette": PALETTE,
        "icons": icons,
    }
    solid_runtime_data = {
        "name": LIBRARY_NAME,
        "version": VERSION,
        "prefix": CONFIG["prefix"],
        "variant": "solid",
        "width": CONFIG["width"],
        "height": CONFIG["height"],
        "palette": PALETTE,
        "icons": solid_icons,
    }

    (DIST_DIR / "icons.js").write_text(
        build_runtime_js(runtime_data, variant="gradient"), encoding="utf-8"
    )
    (DIST_DIR / "icons-solid.js").write_text(
        build_runtime_js(solid_runtime_data, variant="solid"), encoding="utf-8"
    )

    preview_html = build_preview_html(
        CONFIG["prefix"],
        icons,
        set(custom_icons.keys()),
        PALETTE,
        colorido_icons,
        solid_icons,
    )
    (DIST_DIR / "preview.html").write_text(preview_html, encoding="utf-8")
    (ROOT / "index.html").write_text(preview_html, encoding="utf-8")

    print(
        f"OK: {len(icons)} ícones gradiente + {len(solid_icons)} sólidos + {len(colorido_icons)} Colorido originais gerados em {DIST_DIR} e {ROOT / 'index.html'}"
    )


if __name__ == "__main__":
    main()
