#!/usr/bin/env python3
"""Compila a biblioteca de ícones personalizável a partir de `fluent-color` + `src/custom/*.svg`."""
from __future__ import annotations

import colorsys
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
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


def map_color(hex_color: str) -> str:
    raw = hex_color.strip()
    low = raw.lower()
    if low in ("none", "currentcolor", "transparent", "inherit") or not low.startswith("#"):
        return raw
    if len(low) not in (4, 7):
        return raw

    r, g, b = hex_to_rgb(low)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    deg = h * 360.0

    if l >= 0.94:
        return PALETTE["white"]
    if l <= 0.14:
        return PALETTE["carbon"] if s < 0.25 else PALETTE["primary_dark"]
    if s < 0.14:
        if l >= 0.78:
            return PALETTE["primary_soft"]
        if l >= 0.52:
            return PALETTE["neutral_mid"]
        if l >= 0.30:
            return PALETTE["neutral_dark"]
        return PALETTE["carbon"]
    if 75 <= deg <= 165:
        if l >= 0.80:
            return PALETTE["accent_soft"]
        if l >= 0.58:
            return PALETTE["accent_light"]
        if l >= 0.42:
            return PALETTE["accent"]
        if l >= 0.28:
            return PALETTE["accent_dark"]
        return PALETTE["accent_deep"]
    if 25 <= deg < 75:
        if l >= 0.78:
            return PALETTE["accent_soft"]
        if l >= 0.55:
            return PALETTE["accent_light"]
        if l >= 0.38:
            return PALETTE["accent"]
        return PALETTE["accent_dark"]
    if l >= 0.82:
        return PALETTE["primary_soft"]
    if l >= 0.65:
        return PALETTE["primary_light"]
    if l >= 0.48:
        return PALETTE["primary_mid"]
    if l >= 0.32:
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
        lambda m: f'{m.group(1)}="{map_color(m.group(2))}"',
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
    source = CONFIG["source_collection"]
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

    for i in range(0, len(missing), 50):
        chunk = ",".join(missing[i : i + 50])
        url = f"https://api.iconify.design/{source}.json?icons={chunk}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = json.loads(urllib.request.urlopen(req).read().decode("utf-8"))
        raw = data.get("icons", {})
        for name in sorted(raw):
            out[name] = {
                "body": recolor_body(name, raw[name]["body"]),
                "width": raw[name].get("width", data.get("width", CONFIG["width"])),
                "height": raw[name].get("height", data.get("height", CONFIG["height"])),
            }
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
    if re.search(r"^(whatsapp|apps|approvals-app)", name):
        return "apps"
    if re.search(r"^(agents|bot|cloud|code|laptop|phone-laptop|wifi|molecule)", name):
        return "tecnologia"
    if re.search(r"^(lock-|shield|globe-shield|settings|toolbox)", name):
        return "seguranca"
    if re.search(r"^(chart-multiple|data-|database|gauge|poll|arrow-trending-lines|number-symbol-square|board)", name):
        return "dados"
    if re.search(r"^(building-\d+|building-government|building-multiple|library)", name):
        return "edificios"
    if re.search(r"^(person|people|guest|contact-card|building-people|org|checkbox-person|layer-diagonal-person|patient|scan-person|diversity)", name):
        return "usuarios"
    if re.search(r"^(document|clipboard|book|bookmark|notebook|receipt|text-bullet|drafts|folder)", name):
        return "documentos"
    if re.search(r"^(alert|chat|comment|headphone|headset|mail|megaphone|mic|news|phone|question-circle|send|share|video)", name):
        return "comunicacao"
    if re.search(r"^(arrow|chevron|building-home|globe|home|link|list|location|pin|search|table|filter|refresh)", name):
        return "navegacao"
    if re.search(r"^(calendar|shifts)", name):
        return "calendario"
    if re.search(r"^(briefcase|building-store|certificate|coin-|gift|premium|reward|ribbon|savings|trophy|vault|wallet)", name):
        return "financas"
    if re.search(r"^(camera|image|slide-text)", name):
        return "midia"
    if re.search(r"^(add-|checkbox|checkmark|circle-multiple|clock|content-view|delete|design-ideas|dismiss|download|edit|error|eye|fast-forward|flag|form|heart|history|info|lightbulb|options|paint-brush|print|puzzle-piece|save|scan-type|sign-out|star|text-edit-style|upload|warning|wrench)", name):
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
            "body": namespace_ids(f"fc-{name}", body),
            "width": w,
            "height": h,
        }
    return out


def build_preview_html(
    prefix: str,
    icons: dict[str, dict],
    custom_names: set[str],
    palette: dict[str, str],
    colorido_icons: dict[str, dict] | None = None,
) -> str:
    payload = {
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
        "colorido": colorido_icons or {},
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Catálogo de Ícones — {prefix}</title>
<style>
  :root {{
    --bg:#F6F5FA; --card:#FFFFFF; --surface:#F0EEF6; --text:#1A1A1A;
    --muted:#5E5A6E; --border:#DDD7EB; --accent-ui:#3E0E89; --accent-ui-text:#FCFCFC;
  }}
  body.dark {{
    --bg:#0E0C14; --card:#171421; --surface:#211C2F; --text:#F5F4F8;
    --muted:#ABA5BD; --border:#2F2942; --accent-ui:#7644C8; --accent-ui-text:#FCFCFC;
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:Inter,system-ui,-apple-system,sans-serif; background:var(--bg); color:var(--text); padding:20px; }}
  .wrap {{ max-width:1180px; margin:0 auto; display:grid; gap:16px; }}
  .panel {{ background:var(--card); border:1px solid var(--border); border-radius:16px; padding:16px 18px; }}
  header {{ display:flex; gap:12px; align-items:center; justify-content:space-between; flex-wrap:wrap; }}
  h1 {{ margin:0; font-size:1.25rem; display:flex; align-items:center; gap:8px; flex-wrap:wrap; }}
  .subtitle {{ margin:4px 0 0; color:var(--muted); font-size:.86rem; }}
  code {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; background:var(--surface); padding:2px 6px; border-radius:6px; font-size:.86em; }}
  .row {{ display:flex; gap:10px; align-items:center; flex-wrap:wrap; }}
  .btn {{ padding:7px 12px; border:1px solid var(--border); border-radius:9px; background:var(--surface); color:var(--text); cursor:pointer; font-size:.82rem; font-weight:500; }}
  .btn.primary {{ background:var(--accent-ui); color:var(--accent-ui-text); border-color:transparent; }}
  .btn:hover {{ opacity:.92; }}
  input[type="search"], input[type="text"] {{ padding:8px 11px; border:1px solid var(--border); border-radius:9px; background:var(--bg); color:var(--text); font-size:.86rem; }}
  .customizer-grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(160px,1fr)); gap:10px; margin-top:12px; }}
  .token-field {{ background:var(--bg); border:1px solid var(--border); border-radius:10px; padding:8px; display:grid; gap:6px; }}
  .token-field label {{ font-size:.76rem; color:var(--muted); font-weight:500; display:flex; justify-content:space-between; gap:4px; }}
  .color-input-wrap {{ display:flex; align-items:center; gap:6px; }}
  .color-input-wrap input[type="color"] {{ width:32px; height:28px; border:none; background:none; padding:0; cursor:pointer; }}
  .color-input-wrap input[type="text"] {{ width:100%; padding:4px 7px; font-family:ui-monospace,monospace; font-size:.78rem; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(145px,1fr)); gap:12px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:14px; padding:12px; display:flex; flex-direction:column; align-items:center; gap:8px; cursor:pointer; color:var(--text); transition:.15s; }}
  .card:hover {{ border-color:var(--accent-ui); transform:translateY(-2px); }}
  .stage {{ width:100%; height:92px; border-radius:10px; border:1px solid var(--border); background:var(--bg); display:flex; align-items:center; justify-content:center; }}
  .stage.light {{ background:#FCFCFC; }}
  .stage.dark {{ background:#0B0912; }}
  .stage.checker {{ background-image:linear-gradient(45deg,rgba(128,128,128,.16) 25%,transparent 25%),linear-gradient(-45deg,rgba(128,128,128,.16) 25%,transparent 25%),linear-gradient(45deg,transparent 75%,rgba(128,128,128,.16) 75%),linear-gradient(-45deg,transparent 75%,rgba(128,128,128,.16) 75%); background-size:14px 14px; background-position:0 0,0 7px,7px -7px,-7px 0; }}
  .badge {{ font-size:.7rem; padding:2px 6px; border-radius:99px; background:var(--surface); color:var(--muted); }}
  .badge.custom {{ background:#BFFFAF; color:#146C00; font-weight:600; }}
  .modal-bg {{ position:fixed; inset:0; background:rgba(0,0,0,.55); display:none; align-items:center; justify-content:center; padding:16px; z-index:50; }}
  .modal-bg.open {{ display:flex; }}
  .modal {{ background:var(--card); border:1px solid var(--border); border-radius:16px; max-width:560px; width:100%; padding:18px; display:grid; gap:12px; max-height:90vh; overflow:auto; }}
  pre {{ margin:0; padding:10px; border-radius:10px; border:1px solid var(--border); background:var(--bg); font-size:.76rem; overflow:auto; max-height:150px; white-space:pre-wrap; word-break:break-all; }}
  #toast {{ position:fixed; bottom:18px; right:18px; background:var(--accent-ui); color:var(--accent-ui-text); padding:9px 14px; border-radius:9px; font-size:.82rem; opacity:0; transition:.2s; pointer-events:none; z-index:60; }}
  #toast.show {{ opacity:1; }}
  .hidden {{ display:none !important; }}
</style>
</head>
<body>
<div class="wrap">
  <header class="panel">
    <div>
      <h1>Catálogo de Ícones <code id="header-prefix">{prefix}</code></h1>
      <p class="subtitle">Biblioteca personalizável baseada em Fluent UI System Color · <span id="stat-label">{len(icons)} ícones</span></p>
    </div>
    <div class="row">
      <button class="btn" id="toggle-theme">Tema Claro/Escuro</button>
    </div>
  </header>

  <section class="panel">
    <div class="row" style="justify-content:space-between;">
      <strong>Personalização de Cores e Prefixo</strong>
      <div class="row">
        <button class="btn" id="preset-default">Roxo/Verde</button>
        <button class="btn" id="preset-ocean">Oceano</button>
        <button class="btn" id="preset-solar">Solar</button>
        <button class="btn" id="preset-forest">Floresta</button>
        <button class="btn" id="reset-palette">Restaurar</button>
        <button class="btn primary" id="export-palette">Exportar palette.json</button>
      </div>
    </div>
    <div class="row" style="margin-top:12px; padding-top:12px; border-top:1px solid var(--border);">
      <label class="row" style="font-size:.82rem; color:var(--muted);">
        Gerador rápido — Primária:
        <input type="color" id="quick-primary" value="{palette['primary']}">
      </label>
      <label class="row" style="font-size:.82rem; color:var(--muted);">
        Destaque:
        <input type="color" id="quick-accent" value="{palette['accent']}">
      </label>
      <button class="btn" id="apply-quick">Gerar tons automaticamente</button>
      <label class="row" style="font-size:.82rem; color:var(--muted); margin-left:auto;">
        Prefixo:
        <input type="text" id="prefix-input" value="{prefix}" style="width:150px; font-family:ui-monospace,monospace;">
      </label>
    </div>
    <div class="customizer-grid" id="token-grid"></div>
  </section>

  <section class="panel row" style="justify-content:space-between;">
    <input id="q" type="search" placeholder="Filtrar ícone..." style="flex:1; min-width:200px;">
    <div class="row">
      <button class="btn primary filter-btn" data-filter="all">Todos</button>
      <button class="btn filter-btn" data-filter="colorido">Colorido</button>
      <button class="btn filter-btn" data-filter="usuarios">Usuários</button>
      <button class="btn filter-btn" data-filter="documentos">Documentos</button>
      <button class="btn filter-btn" data-filter="comunicacao">Comunicação</button>
      <button class="btn filter-btn" data-filter="navegacao">Navegação</button>
      <button class="btn filter-btn" data-filter="acoes">Ações/UI</button>
      <button class="btn filter-btn" data-filter="calendario">Calendário</button>
      <button class="btn filter-btn" data-filter="financas">Finanças</button>
      <button class="btn filter-btn" data-filter="midia">Mídia</button>
      <button class="btn filter-btn" data-filter="dados">Dados</button>
      <button class="btn filter-btn" data-filter="seguranca">Segurança</button>
      <button class="btn filter-btn" data-filter="tecnologia">Tecnologia</button>
      <button class="btn filter-btn" data-filter="apps">Apps</button>
      <button class="btn filter-btn" data-filter="edificios">Edifícios</button>
      <button class="btn filter-btn" data-filter="geral">Geral</button>
    </div>
    <div class="row" style="width:100%; padding-top:8px; border-top:1px solid var(--border); justify-content:space-between;">
      <div class="row">
        <span style="font-size:.82rem; color:var(--muted);">Dimensão:</span>
        <button class="btn primary dim-btn" data-dim="all">Todas</button>
        <button class="btn dim-btn" data-dim="16">16px</button>
        <button class="btn dim-btn" data-dim="20">20px</button>
        <button class="btn dim-btn" data-dim="24">24px</button>
        <button class="btn dim-btn" data-dim="28">28px</button>
        <button class="btn dim-btn" data-dim="32">32px</button>
        <button class="btn dim-btn" data-dim="48">48px</button>
      </div>
      <div class="row">
        <label class="row" style="font-size:.82rem; color:var(--muted);">
          Zoom
          <input type="range" id="size-range" min="20" max="72" step="2" value="40">
          <span id="size-val" style="font-family:ui-monospace,monospace;">40px</span>
        </label>
        <div class="row">
          <button class="btn primary stage-btn" data-stage="auto">Auto</button>
          <button class="btn stage-btn" data-stage="light">Claro</button>
          <button class="btn stage-btn" data-stage="dark">Escuro</button>
          <button class="btn stage-btn" data-stage="checker">Grade</button>
        </div>
      </div>
    </div>
  </section>

  <main class="grid" id="grid"></main>
</div>

<div class="modal-bg" id="modal">
  <div class="modal">
    <div class="row" style="justify-content:space-between;">
      <div>
        <strong id="m-name" style="font-family:ui-monospace,monospace;"></strong>
        <div id="m-slug" style="font-size:.78rem; color:var(--muted); font-family:ui-monospace,monospace;"></div>
      </div>
      <button class="btn" id="m-close">Fechar</button>
    </div>
    <div class="stage" id="m-preview" style="height:140px;"></div>
    <div class="row" style="justify-content:space-between;">
      <code id="m-iconify" style="flex:1; overflow:auto;"></code>
      <button class="btn primary" id="m-copy-iconify">Copiar</button>
    </div>
    <div class="row" style="justify-content:space-between;">
      <span style="font-size:.8rem; color:var(--muted);">SVG inline com as cores atuais</span>
      <div class="row">
        <button class="btn" id="m-copy-svg">Copiar SVG</button>
        <button class="btn" id="m-dl-svg">Baixar .svg</button>
      </div>
    </div>
    <pre id="m-svg-code"></pre>
  </div>
</div>
<div id="toast"></div>

<script>
  const DATA = {data_json};
  const BASE_PALETTE = {{ ...DATA.palette }};
  let currentPalette = {{ ...DATA.palette }};
  let currentPrefix = DATA.prefix;
  let state = {{ q: '', filter: 'all', dim: 'all', size: 40, stage: 'auto' }};
  let activeName = null;
  let uid = 0;

  const PRESETS = {{
    default: {{ ...BASE_PALETTE }},
    ocean: {{ ...BASE_PALETTE, primary:'#0B5CAD', primary_dark:'#073568', primary_mid:'#2B82D9', primary_light:'#85BEFA', primary_soft:'#E3F1FF', accent:'#00C2B8', accent_dark:'#00948C', accent_deep:'#005B56', accent_light:'#5CE6DE', accent_soft:'#C7FAF7', neutral_mid:'#B7CEE3', neutral_dark:'#455D75' }},
    solar: {{ ...BASE_PALETTE, primary:'#C2410C', primary_dark:'#7C2D12', primary_mid:'#EA580C', primary_light:'#FDBA74', primary_soft:'#FFF1E6', accent:'#EAB308', accent_dark:'#CA8A04', accent_deep:'#854D0E', accent_light:'#FDE047', accent_soft:'#FEF9C3', neutral_mid:'#DEC7B8', neutral_dark:'#6B5142' }},
    forest: {{ ...BASE_PALETTE, primary:'#15803D', primary_dark:'#14532D', primary_mid:'#22C55E', primary_light:'#86EFAC', primary_soft:'#E8FCEB', accent:'#0EA5E9', accent_dark:'#0284C7', accent_deep:'#075985', accent_light:'#7DD3FC', accent_soft:'#E0F2FE', neutral_mid:'#B6D4C2', neutral_dark:'#446350' }}
  }};

  const TOKEN_LABELS = {{
    primary:'Primária', primary_dark:'Prim. escura', primary_mid:'Prim. média', primary_light:'Prim. clara', primary_soft:'Prim. suave',
    accent:'Destaque', accent_dark:'Dest. escura', accent_deep:'Dest. profunda', accent_light:'Dest. clara', accent_soft:'Dest. suave',
    white:'Branco', carbon:'Grafite', black:'Preto', neutral_mid:'Neutra média', neutral_dark:'Neutra escura'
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

  let activeMode = 'recolor';

  function renderSvg(name, size, suffix='', mode='recolor') {{
    const icon = mode === 'colorido' ? DATA.colorido[name] : DATA.icons[name];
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
    clearTimeout(window.__tt); window.__tt = setTimeout(() => t.classList.remove('show'), 1600);
  }}

  function copy(text, msg) {{
    navigator.clipboard?.writeText(text).then(() => toast(msg));
  }}

  function renderTokenFields() {{
    const grid = document.getElementById('token-grid');
    grid.innerHTML = Object.entries(currentPalette).map(([token, hex]) => `
      <div class="token-field">
        <label><span>${{TOKEN_LABELS[token] || token}}</span><span style="font-family:monospace;">${{token}}</span></label>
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
        renderGrid(); if (activeName) openModal(activeName);
      }});
    }});
    grid.querySelectorAll('input[type="text"]').forEach(inp => {{
      inp.addEventListener('input', e => {{
        const tok = e.target.dataset.tokenHex;
        const val = e.target.value.trim().toUpperCase();
        if (/^#[0-9A-F]{{6}}$/.test(val)) {{
          currentPalette[tok] = val;
          grid.querySelector(`input[data-token="${{tok}}"]`).value = val;
          renderGrid(); if (activeName) openModal(activeName);
        }}
      }});
    }});
  }}

  function matchesDim(icon) {{
    return state.dim === 'all' || String(icon.width) === state.dim;
  }}

  function renderGrid() {{
    const cls = state.stage === 'auto' ? '' : state.stage;
    if (state.filter === 'colorido') {{
      const allColorido = Object.keys(DATA.colorido || {{}}).sort();
      const names = allColorido.filter(n => n.includes(state.q) && matchesDim(DATA.colorido[n]));
      document.getElementById('stat-label').textContent = `${{names.length}} de ${{allColorido.length}} ícones (Colorido original)`;
      document.getElementById('grid').innerHTML = names.map(name => `<button class="card" data-name="${{name}}" data-mode="colorido">
        <div class="stage ${{cls}}">${{renderSvg(name, state.size, 'fc'+(++uid), 'colorido')}}</div>
        <span style="font-size:.78rem; font-family:ui-monospace,monospace;">${{name}}</span>
        <span class="badge">colorido · ${{DATA.colorido[name].width}}px</span>
      </button>`).join('');
      document.querySelectorAll('.card').forEach(c => c.addEventListener('click', () => openModal(c.dataset.name, c.dataset.mode)));
      return;
    }}
    const names = Object.keys(DATA.icons).sort().filter(n =>
      n.includes(state.q) &&
      (state.filter === 'all' || DATA.icons[n].category === state.filter) &&
      matchesDim(DATA.icons[n])
    );
    document.getElementById('stat-label').textContent = `${{names.length}} de ${{Object.keys(DATA.icons).length}} ícones`;
    const catLabels = {{ usuarios:'usuários', documentos:'documentos', comunicacao:'comunicação', navegacao:'navegação', acoes:'ações/ui', calendario:'calendário', financas:'finanças', midia:'mídia', dados:'dados', seguranca:'segurança', tecnologia:'tecnologia', apps:'apps', edificios:'edifícios', geral:'geral' }};
    document.getElementById('grid').innerHTML = names.map(name => {{
      const icon = DATA.icons[name];
      const cat = icon.category;
      const label = catLabels[cat] || cat;
      return `<button class="card" data-name="${{name}}" data-mode="recolor">
        <div class="stage ${{cls}}">${{renderSvg(name, state.size, 'g'+(++uid), 'recolor')}}</div>
        <span style="font-size:.78rem; font-family:ui-monospace,monospace;">${{name}}</span>
        <span class="badge">${{label}}</span>
      </button>`;
    }}).join('');
    document.querySelectorAll('.card').forEach(c => c.addEventListener('click', () => openModal(c.dataset.name, c.dataset.mode)));
  }}

  function openModal(name, mode='recolor') {{
    activeName = name;
    activeMode = mode;
    const icon = mode === 'colorido' ? DATA.colorido[name] : DATA.icons[name];
    const slug = mode === 'colorido' ? `fluent-color:${{name}}` : `${{currentPrefix}}:${{name}}`;
    document.getElementById('m-name').textContent = name;
    document.getElementById('m-slug').textContent = slug;
    document.getElementById('m-preview').className = 'stage ' + (state.stage === 'auto' ? '' : state.stage);
    document.getElementById('m-preview').innerHTML = renderSvg(name, 88, 'm'+(++uid), mode);
    document.getElementById('m-iconify').textContent = `<iconify-icon icon="${{slug}}"></iconify-icon>`;
    document.getElementById('m-svg-code').textContent = renderSvg(name, icon.width, '', mode);
    document.getElementById('modal').classList.add('open');
  }}

  document.getElementById('q').addEventListener('input', e => {{ state.q = e.target.value.trim().toLowerCase(); renderGrid(); }});
  document.getElementById('prefix-input').addEventListener('input', e => {{
    currentPrefix = e.target.value.trim() || 'custom-color';
    document.getElementById('header-prefix').textContent = currentPrefix;
    if (activeName) openModal(activeName, activeMode);
  }});
  document.getElementById('size-range').addEventListener('input', e => {{
    state.size = Number(e.target.value);
    document.getElementById('size-val').textContent = state.size + 'px';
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
  document.querySelectorAll('.stage-btn').forEach(b => b.addEventListener('click', () => {{
    state.stage = b.dataset.stage;
    document.querySelectorAll('.stage-btn').forEach(x => x.classList.toggle('primary', x === b));
    renderGrid(); if (activeName) openModal(activeName);
  }}));
  document.getElementById('toggle-theme').addEventListener('click', () => document.body.classList.toggle('dark'));
  document.getElementById('apply-quick').addEventListener('click', () => {{
    const [ph, ps, pl] = hexToHsl(document.getElementById('quick-primary').value);
    const [ah, as, al] = hexToHsl(document.getElementById('quick-accent').value);
    currentPalette.primary = hslToHex(ph, ps, pl);
    currentPalette.primary_dark = hslToHex(ph, Math.min(100, ps+8), Math.max(12, pl-14));
    currentPalette.primary_mid = hslToHex(ph, Math.max(20, ps-12), Math.min(68, pl+18));
    currentPalette.primary_light = hslToHex(ph, Math.max(20, ps-10), Math.min(82, pl+38));
    currentPalette.primary_soft = hslToHex(ph, Math.max(30, ps-5), 94);
    currentPalette.accent = hslToHex(ah, as, al);
    currentPalette.accent_dark = hslToHex(ah, as, Math.max(18, al-10));
    currentPalette.accent_deep = hslToHex(ah, as, Math.max(12, al-24));
    currentPalette.accent_light = hslToHex(ah, Math.max(30, as-10), Math.min(80, al+20));
    currentPalette.accent_soft = hslToHex(ah, Math.max(30, as-5), 90);
    renderTokenFields(); renderGrid(); toast('Tons gerados com sucesso!');
  }});
  document.getElementById('preset-default').addEventListener('click', () => {{ currentPalette = {{...PRESETS.default}}; renderTokenFields(); renderGrid(); toast('Preset: Roxo/Verde'); }});
  document.getElementById('preset-ocean').addEventListener('click', () => {{ currentPalette = {{...PRESETS.ocean}}; renderTokenFields(); renderGrid(); toast('Preset: Oceano'); }});
  document.getElementById('preset-solar').addEventListener('click', () => {{ currentPalette = {{...PRESETS.solar}}; renderTokenFields(); renderGrid(); toast('Preset: Solar'); }});
  document.getElementById('preset-forest').addEventListener('click', () => {{ currentPalette = {{...PRESETS.forest}}; renderTokenFields(); renderGrid(); toast('Preset: Floresta'); }});
  document.getElementById('reset-palette').addEventListener('click', () => {{ currentPalette = {{...BASE_PALETTE}}; renderTokenFields(); renderGrid(); toast('Paleta restaurada'); }});
  document.getElementById('export-palette').addEventListener('click', () => {{
    const blob = new Blob([JSON.stringify(currentPalette, null, 2) + '\\n'], {{type:'application/json'}});
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'palette.json'; a.click(); URL.revokeObjectURL(a.href);
    toast('palette.json exportado!');
  }});
  document.getElementById('m-close').addEventListener('click', () => {{ document.getElementById('modal').classList.remove('open'); activeName = null; }});
  document.getElementById('modal').addEventListener('click', e => {{ if (e.target.id === 'modal') {{ document.getElementById('modal').classList.remove('open'); activeName = null; }} }});
  document.getElementById('m-copy-iconify').addEventListener('click', () => copy(document.getElementById('m-iconify').textContent, 'Snippet Iconify copiado!'));
  document.getElementById('m-copy-svg').addEventListener('click', () => {{
    const icon = activeMode === 'colorido' ? DATA.colorido[activeName] : DATA.icons[activeName];
    copy(renderSvg(activeName, icon.width, '', activeMode), 'SVG copiado!');
  }});
  document.getElementById('m-dl-svg').addEventListener('click', () => {{
    const icon = activeMode === 'colorido' ? DATA.colorido[activeName] : DATA.icons[activeName];
    const blob = new Blob([renderSvg(activeName, icon.width, '', activeMode)], {{type:'image/svg+xml'}});
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = activeName + '.svg'; a.click(); URL.revokeObjectURL(a.href);
  }});

  renderTokenFields();
  renderGrid();
</script>
</body>
</html>
"""


def main() -> None:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    icons = fetch_source_icons()
    custom_icons = load_custom_icons()
    icons.update(custom_icons)
    colorido_icons = load_fluent_original_icons()

    collection = {
        "prefix": CONFIG["prefix"],
        "width": CONFIG["width"],
        "height": CONFIG["height"],
        "icons": icons,
    }

    (DIST_DIR / "icons.json").write_text(
        json.dumps(collection, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    js_bundle = (
        f"/* Biblioteca {CONFIG['prefix']} — gerada por build.py */\n"
        "(() => {\n"
        f"    const collection = {json.dumps(collection, ensure_ascii=False, indent=2)};\n"
        "    function register() {\n"
        "        const el = customElements.get('iconify-icon');\n"
        "        if (el && typeof el.addCollection === 'function') { el.addCollection(collection); return true; }\n"
        "        if (window.Iconify && typeof window.Iconify.addCollection === 'function') { window.Iconify.addCollection(collection); return true; }\n"
        "        return false;\n"
        "    }\n"
        "    if (!register()) customElements.whenDefined('iconify-icon').then(register);\n"
        "})();\n"
    )
    (DIST_DIR / "icons.js").write_text(js_bundle, encoding="utf-8")
    preview_html = build_preview_html(
        CONFIG["prefix"], icons, set(custom_icons.keys()), PALETTE, colorido_icons
    )
    (DIST_DIR / "preview.html").write_text(preview_html, encoding="utf-8")
    (ROOT / "index.html").write_text(preview_html, encoding="utf-8")

    print(
        f"OK: {len(icons)} ícones customizáveis + {len(colorido_icons)} ícones Colorido originais gerados em {DIST_DIR} e {ROOT / 'index.html'}"
    )


if __name__ == "__main__":
    main()
