#!/usr/bin/env python3
"""Construye el dashboard del proyecto (GitHub Pages) desde dashboard/estado.json.

Uso:
    python scripts/build_dashboard.py            # escribe _site/index.html

Solo usa la biblioteca estándar. Las cifras salen de dashboard/estado.json; lo que
ahí vale null se muestra como pendiente, nunca se rellena.

El estilo y los helpers de gráficos son los mismos que los del dashboard hermano
Ssal_Psal_interactome, para que los dos proyectos se lean igual.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dashboard" / "estado.json"
ASSETS = ROOT / "dashboard" / "assets"
OUT = ROOT / "_site"

ESTADOS = {"done": "Hecho", "in_progress": "En curso", "todo": "Pendiente"}


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def miles(n) -> str:
    if isinstance(n, float):
        return f"{n:.1f}".rstrip("0").rstrip(".").replace(".", ",") or "0"
    return f"{n:,}".replace(",", ".")


def git_commit() -> str | None:
    sha = os.environ.get("GITHUB_SHA")
    if sha:
        return sha[:7]
    try:
        return subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except Exception:
        return None


# ---------------------------------------------------------------- gráficos SVG

def hbars(rows, width=560, bar_h=22, gap=10, label_w=110, css="s1", unit="", fmt=None):
    """Barras horizontales de una serie, con etiqueta directa y tooltip."""
    fmt = fmt or miles
    vmax = max(r[1] for r in rows) or 1
    plot_w = width - label_w - 70
    h = len(rows) * (bar_h + gap) - gap
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img" class="chart-svg">']
    for i, (lab, v, tip) in enumerate(rows):
        y = i * (bar_h + gap)
        w = max(2, v / vmax * plot_w)
        cls = css(lab) if callable(css) else css
        out.append(
            f'<g class="hit" tabindex="0" data-tip="{esc(tip)}">'
            f'<rect x="0" y="{y}" width="{width}" height="{bar_h}" fill="transparent"/>'
            f'<text x="{label_w - 8}" y="{y + bar_h / 2 + 4}" text-anchor="end" class="ax">{esc(lab)}</text>'
            f'<rect x="{label_w}" y="{y}" width="{w:.1f}" height="{bar_h}" rx="4" class="{cls}"/>'
            f'<text x="{label_w + w + 6:.1f}" y="{y + bar_h / 2 + 4}" class="val">{fmt(v)}{unit}</text></g>'
        )
    out.append("</svg>")
    return "".join(out)


def stacked(segs, width=560, h=26, unit=""):
    """Una barra apilada; segs = [(etiqueta, valor, clase_css)]."""
    total = sum(s[1] for s in segs)
    x = 0.0
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img" class="chart-svg">']
    for lab, v, cls in segs:
        w = v / total * width
        out.append(
            f'<g class="hit" tabindex="0" data-tip="{esc(lab)}: {miles(v)}{unit} ({v / total:.0%})">'
            f'<rect x="{x + 1:.1f}" y="0" width="{max(1, w - 2):.1f}" height="{h}" rx="4" class="{cls}"/></g>'
        )
        x += w
    out.append("</svg>")
    legend = "".join(
        f'<span class="lg"><i class="sw {cls}"></i>{esc(lab)} <b>{miles(v)}{unit}</b></span>'
        for lab, v, cls in segs
    )
    return "".join(out) + f'<div class="legend">{legend}</div>'


def table(headers, rows, num_cols=(), row_cls=()):
    th = "".join(f'<th class="{"num" if i in num_cols else ""}">{esc(h)}</th>' for i, h in enumerate(headers))
    body = []
    for j, r in enumerate(rows):
        tds = "".join(f'<td class="{"num" if i in num_cols else ""}">{c}</td>' for i, c in enumerate(r))
        cls = f' class="{row_cls[j]}"' if j < len(row_cls) and row_cls[j] else ""
        body.append(f"<tr{cls}>{tds}</tr>")
    return f'<div class="scroll"><table><thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def pending(titulo, texto):
    return (f'<div class="card pending"><span class="pill">Pendiente</span> <b>{esc(titulo)}.</b> '
            f'<span class="muted">{esc(texto)}</span></div>')


# ---------------------------------------------------------------- página

def build(d: dict) -> str:
    commit = git_commit()
    built = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    repo = d["repo_url"]

    # Tiles
    tiles = []
    for t in d["tiles"]:
        val = esc(t["valor"]) if t["valor"] is not None else "—"
        cls = "tile card" + ("" if t["valor"] is not None else " empty")
        tiles.append(f'<div class="{cls}"><div class="label">{esc(t["label"])}</div>'
                     f'<div class="value">{val}</div><div class="sub">{esc(t["sub"])}</div></div>')
    n_done = sum(f["estado"] == "done" for f in d["fases"])
    cur = next((f for f in d["fases"] if f["estado"] != "done"), None)
    tiles.append(f'<div class="tile card"><div class="label">Etapas completadas</div>'
                 f'<div class="value">{n_done} de {len(d["fases"])}</div>'
                 f'<div class="sub">en curso: {esc(cur["num"] + " · " + cur["titulo"]) if cur else "—"}</div></div>')

    hallazgos = "".join(f"<li><b>{esc(a)}</b> {esc(b)}</li>" for a, b in d["hallazgos"])

    fases = "".join(
        f'<div class="phase card {f["estado"]}"><div class="top"><span class="num">{esc(f["num"])}</span>'
        f'<h3>{esc(f["titulo"])}</h3></div>'
        f'<div class="status"><span class="dot"></span>{ESTADOS[f["estado"]]}</div>'
        f'<p>{esc(f["texto"])}</p><details><summary>Detalles</summary><p>{esc(f["detalle"])}</p></details></div>'
        for f in d["fases"]
    )

    # Cribado
    cr = d["cribado"]
    cr_chart = hbars([(b["brazo"], b["hits"],
                       f'{b["brazo"]}: {miles(b["hits"])} hits de {miles(b["pares"])} pares ({b["tasa"]})')
                      for b in cr["brazos"]], label_w=130)
    cr_tab = table(["Brazo", "Pares evaluados", "Hits", "Tasa"],
                   [[esc(b["brazo"]), miles(b["pares"]), miles(b["hits"]), esc(b["tasa"])] for b in cr["brazos"]],
                   (1, 2, 3))
    fam_bar = stacked([(f["familia"], f["pct"], c)
                       for f, c in zip(cr["familias"], ("neutral", "s3", "s1", "s2"))], unit="%")

    # Candidatos
    cand_tab = table(
        ["Candidato", "Forma modelada", "aa", "Puentes", "P1", "En Chalimus", "Rol"],
        [[f'<b>{esc(c["id"])}</b>', esc(c["forma"]), c["aa"], c["puentes"],
          f'<span class="tag {"t1" if c["p1"].startswith("Arg") else "t2"}">{esc(c["p1"])}</span>',
          esc(c["chalimus"]),
          f'<span class="note">{esc(c["rol"])}</span>'] for c in d["candidatos"]],
        (2, 3, 5))
    cand_notas = "".join(f'<li><b>{esc(c["id"])}.</b> {esc(c["nota"])}</li>' for c in d["candidatos"])

    # Complejos
    cx = d["complejos"]
    cx_tab = table(["Complejo", "iptm", "ipde", "P1", "Distancia al ácido"],
                   [[f'<b>{esc(c["par"])}</b>' if c["foco"] else esc(c["par"]),
                     esc(c["iptm"]), esc(c["ipde"]), esc(c["p1"]),
                     esc(c["dist"]) if "Å" in c["dist"] else f'<span class="muted">{esc(c["dist"])}</span>']
                    for c in cx],
                   (1, 2, 4), [("foco" if c["foco"] else "") for c in cx])
    cx_chart = hbars([(c["par"].replace(" × ", " x "), float(c["ipde"].split()[0].replace(",", ".")),
                       f'{c["par"]}: error esperado de la interfaz {c["ipde"]}, iptm {c["iptm"]}')
                      for c in cx],
                     label_w=190, bar_h=18, gap=7,
                     css=lambda lab: "s1" if lab.startswith("031639") else "s2", unit=" Å",
                     fmt=lambda v: f"{v:.2f}".replace(".", ","))
    itf = d["interfaces"]
    itf_chart = hbars([(i["complejo"].replace(" × ", " x "), i["contactos"],
                        f'{i["complejo"]}: {miles(i["contactos"])} contactos, '
                        f'{i["res_inh"]} residuos del inhibidor y {i["res_prot"]} de la proteasa')
                       for i in itf], label_w=190, bar_h=18, gap=7, css="s3")
    itf_tab = table(["Complejo", "Contactos", "Residuos del inhibidor", "Residuos de la proteasa", "Distancia mínima"],
                    [[esc(i["complejo"]), miles(i["contactos"]), i["res_inh"], i["res_prot"], esc(i["dmin"])]
                     for i in itf], (1, 2, 3, 4))

    # Constructos
    co_tab = table(["Constructo", "Proteína (aa)", "Inserto (pb)", "GC", "Plásmido (pb)"],
                   [[f'<b>{esc(c["nombre"])}</b>', c["aa"], miles(c["pb"]), esc(c["gc"]), miles(c["plasmido"])]
                    for c in d["constructos"]], (1, 2, 3, 4))
    pe = d["pedido"]
    pedido_tab = table(["Campo", "Valor"],
                       [["Orden", f'<b>{esc(pe["orden"])}</b> · {esc(pe["proveedor"])}'],
                        ["Estado", esc(pe["estado"])],
                        ["Plazo", esc(pe["plazo"])],
                        ["Entrega", esc(pe["entrega"])]])

    entradas = "".join(
        f'<li><span class="muted">○</span> {esc(e["nombre"])}: {esc(e["estado"])}</li>' for e in d["entradas"])
    pendientes = "".join(pending(p["titulo"], p["texto"]) for p in d["pendientes"])
    abiertas = "".join(f"<li>{esc(x)}</li>" for x in d["decisiones_abiertas"])
    resueltas = "".join(f"<li>{esc(x)}</li>" for x in d["decisiones_resueltas"])
    commit_html = f' desde <a href="{repo}/commit/{commit}">{commit}</a>' if commit else ""

    return TEMPLATE.format(
        titulo=esc(d["titulo"]), lema=esc(d["lema"]), resumen=d["resumen"],
        actualizado=esc(d["actualizado"]), built=built, commit=commit_html, computo=esc(d["computo"]),
        tiles="".join(tiles), hallazgos=hallazgos, fases=fases,
        cr_fuente=esc(cr["fuente"]), cr_regla=esc(cr["regla"]), cr_chart=cr_chart, cr_tab=cr_tab,
        cr_enriq=esc(cr["enriquecimiento"]), fam_bar=fam_bar, cr_aviso=esc(cr["aviso"]),
        cand_tab=cand_tab, cand_notas=cand_notas,
        cx_chart=cx_chart, cx_tab=cx_tab, itf_chart=itf_chart, itf_tab=itf_tab,
        itf_nota=esc(d["interfaces_nota"]),
        co_tab=co_tab, co_nota=esc(d["constructos_nota"]), pedido_tab=pedido_tab, pedido_nota=esc(pe["nota"]),
        entradas=entradas, pendientes=pendientes, abiertas=abiertas, resueltas=resueltas,
        n_resueltas=len(d["decisiones_resueltas"]), repo=repo, protocolo=esc(d["protocolo_url"]),
    )


TEMPLATE = """<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<style>
:root {{
  color-scheme: light;
  --surface-0: #f6f5f2; --surface-1: #fcfcfb; --border: #e3e1db;
  --text-primary: #191919; --text-secondary: #52514e; --text-muted: #77756f;
  --track: #e6e4de; --neutral: #b9b6ad;
  --series-1: #257de0; --series-2: #f47230; --series-3: #00b894;
  --done: #008a17; --bad: #c62828; --link: #1c5cab;
}}
@media (prefers-color-scheme: dark) {{
  :root:where(:not([data-theme="light"])) {{
    color-scheme: dark;
    --surface-0: #121211; --surface-1: #1a1a19; --border: #2e2e2c;
    --text-primary: #efefef; --text-secondary: #c3c2b7; --text-muted: #9a988f;
    --track: #383835; --neutral: #5c5b57;
    --series-1: #338ced; --series-2: #e76624; --series-3: #00a888;
    --done: #0aac23; --bad: #eb6263; --link: #86b6ef;
  }}
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--surface-0); color: var(--text-primary);
  font: 15px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }}
a {{ color: var(--link); }}
main {{ max-width: 1120px; margin: 0 auto; padding: 32px 16px 64px; }}
header h1 {{ margin: 0; font-size: 28px; letter-spacing: -0.01em; }}
header p {{ margin: 4px 0 0; color: var(--text-secondary); }}
header .tagline {{ margin: 6px 0 0; font-size: 18px; font-style: italic; color: var(--text-primary); }}
.nav {{ margin-top: 10px; font-size: 14px; }}
.updated {{ font-size: 13px; color: var(--text-muted); margin-top: 10px; }}
section {{ margin-top: 36px; }}
h2 {{ font-size: 17px; margin: 0 0 4px; }}
h3 {{ font-size: 15px; margin: 18px 0 6px; }}
.lede {{ margin: 0 0 12px; color: var(--text-secondary); font-size: 14px; max-width: 820px; }}
.card {{ background: var(--surface-1); border: 1px solid var(--border); border-radius: 10px; }}
.tiles {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 12px; margin-top: 24px; }}
.tile {{ padding: 16px; min-width: 0; }}
.tile .label {{ font-size: 13px; color: var(--text-secondary); }}
.tile .value {{ font-size: 30px; font-weight: 600; font-variant-numeric: tabular-nums; margin-top: 2px; }}
.tile.empty .value {{ color: var(--text-muted); }}
.tile .sub {{ font-size: 13px; color: var(--text-muted); }}
.findings {{ padding: 14px 16px; margin-top: 12px; }}
.findings .head {{ font-weight: 600; }}
.findings ul {{ margin: 6px 0 0; padding-left: 18px; font-size: 14px; color: var(--text-secondary); }}
.findings li + li {{ margin-top: 4px; }}
.findings b {{ color: var(--text-primary); }}
.phases {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 12px; }}
.phase {{ padding: 14px 16px; min-width: 0; }}
.phase .top {{ display: flex; align-items: baseline; gap: 8px; }}
.phase .num {{ font-size: 12px; color: var(--text-muted); font-variant-numeric: tabular-nums; }}
.phase h3 {{ margin: 0; font-size: 15px; }}
.phase .status {{ display: inline-flex; align-items: center; gap: 6px; font-size: 12px; color: var(--text-secondary); margin-top: 6px; }}
.phase .dot {{ width: 10px; height: 10px; border-radius: 50%; border: 2px solid var(--track); }}
.phase.done .dot {{ border-color: var(--done); background: var(--done); }}
.phase.in_progress .dot {{ border-color: var(--series-1); background: var(--series-1); }}
.phase.in_progress {{ border-color: var(--series-1); }}
.phase p {{ margin: 6px 0 0; font-size: 13px; color: var(--text-secondary); }}
.phase details {{ margin-top: 8px; font-size: 12px; }}
.phase details p {{ font-size: 12px; color: var(--text-muted); }}
.panel {{ padding: 16px; margin-top: 12px; }}
.grid2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 12px; }}
.chart-svg {{ display: block; max-width: 640px; overflow: visible; }}
.chart-svg .ax {{ font-size: 12px; fill: var(--text-secondary); }}
.chart-svg .val {{ font-size: 12px; fill: var(--text-primary); font-variant-numeric: tabular-nums; }}
.s1 {{ fill: var(--series-1); background: var(--series-1); }}
.s2 {{ fill: var(--series-2); background: var(--series-2); }}
.s3 {{ fill: var(--series-3); background: var(--series-3); }}
.neutral {{ fill: var(--neutral); background: var(--neutral); }}
.plan {{ fill: none; stroke: var(--series-1); stroke-width: 1.5; stroke-dasharray: 4 3; }}
.hit:hover rect:not([fill]), .hit:focus rect:not([fill]) {{ opacity: .8; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 14px; margin-top: 8px; font-size: 13px; color: var(--text-secondary); }}
.lg b {{ color: var(--text-primary); font-variant-numeric: tabular-nums; }}
.sw {{ display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 6px; vertical-align: -1px; }}
.scroll {{ overflow-x: auto; }}
table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
th, td {{ text-align: left; padding: 9px 12px; border-bottom: 1px solid var(--border); vertical-align: middle; }}
th {{ font-size: 12px; font-weight: 600; color: var(--text-secondary); text-transform: uppercase; letter-spacing: .04em; }}
tr:last-child td {{ border-bottom: 0; }}
td.num, th.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
details.tv {{ margin-top: 10px; font-size: 13px; }}
.note, .muted {{ color: var(--text-muted); }}
.note {{ font-size: 12px; }}
.small {{ font-size: 13px; color: var(--text-secondary); max-width: 820px; }}
.tag {{ font-size: 11px; border: 1px solid var(--border); border-radius: 999px; padding: 1px 8px; color: var(--text-primary); }}
.tag.t1 {{ border-color: var(--series-1); }} .tag.t2 {{ border-color: var(--series-2); }}
.pending {{ padding: 12px 16px; margin-top: 10px; font-size: 14px; border-style: dashed; }}
.pill {{ font-size: 11px; text-transform: uppercase; letter-spacing: .05em; border: 1px solid var(--border);
  border-radius: 999px; padding: 1px 8px; color: var(--text-muted); margin-right: 4px; }}
.warn {{ padding: 12px 16px; margin-top: 10px; font-size: 13px; color: var(--text-secondary); border-left: 3px solid var(--series-2); }}
.ok {{ color: var(--done); }} .bad {{ color: var(--bad); }}
ul.plain {{ list-style: none; padding-left: 0; font-size: 14px; }} ul.plain li {{ margin: 4px 0; }}
footer {{ margin-top: 40px; font-size: 13px; color: var(--text-muted); }}
#tip {{ position: fixed; pointer-events: none; background: var(--text-primary); color: var(--surface-0);
  font-size: 12px; padding: 5px 8px; border-radius: 6px; opacity: 0; transition: opacity .1s; max-width: 280px; z-index: 9; }}
@media (max-width: 420px) {{ .tiles {{ grid-template-columns: 1fr 1fr; gap: 8px; }} .tile .value {{ font-size: 24px; }} }}
.fig {{ display: block; width: 100%; max-width: 760px; margin-top: 10px; border-radius: 8px;
  border: 1px solid var(--border); background: var(--surface-1); }}
tr.foco td {{ background: var(--surface-0); }}
.warn.card {{ background: var(--surface-1); }}
</style>
</head>
<body>
<main>
<header>
  <h1>{titulo}</h1>
  <p class="tagline">{lema}</p>
  <p>{resumen}</p>
  <div class="updated">Datos al {actualizado} · página construida {built}{commit} · {computo}</div>
  <div class="nav">Ir a: <a href="#fases">Etapas</a> · <a href="#cribado">Cribado</a> · <a href="#candidatos">Candidatos</a> ·
    <a href="#complejos">Complejos</a> · <a href="#constructos">Constructos</a> · <a href="#entradas">Datos</a> ·
    <a href="#decisiones">Decisiones</a></div>
</header>

<div class="tiles">{tiles}</div>

<div class="findings card">
  <div class="head">Hallazgos hasta ahora</div>
  <ul>{hallazgos}</ul>
</div>

<section id="fases">
  <h2>Etapas</h2>
  <p class="lede">Ocho pasos, del cribado a la inmunización. Lo marcado como pendiente aún no se ha corrido.</p>
  <div class="phases">{fases}</div>
</section>

<section id="cribado">
  <h2>El cribado que originó el proyecto</h2>
  <p class="lede">{cr_fuente}. Co-plegamiento masivo de cadenas del piojo contra socios de salmón, con la regla de llamada calibrada contra un brazo nulo: {cr_regla}.</p>
  <div class="grid2">
    <div class="card panel">
      <h3 style="margin-top:0">Hits por brazo</h3>
      {cr_chart}
      <p class="note">Enriquecimiento: {cr_enriq}.</p>
      <details class="tv"><summary>Tabla</summary>{cr_tab}</details>
    </div>
    <div class="card panel">
      <h3 style="margin-top:0">Familias entre los hits</h3>
      {fam_bar}
      <p class="small" style="margin-top:12px">Los Kunitz son una minoría de los hits, pero son la familia con mecanismo de inhibición conocido y tamaño manejable para producir en bacteria.</p>
    </div>
  </div>
  <div class="warn card">{cr_aviso}</div>
</section>

<section id="candidatos">
  <h2>Los tres candidatos</h2>
  <p class="lede">Inhibidores de proteasa del tipo Kunitz/BPTI. El residuo P1, que cae justo después de la segunda cisteína del dominio, es el que entra al bolsillo de especificidad de la proteasa y decide a quién inhibe.</p>
  <div class="card panel">{cand_tab}</div>
  <div class="findings card"><ul>{cand_notas}</ul></div>
</section>

<section id="complejos">
  <h2>Modelación de complejos</h2>
  <p class="lede">{itf_nota}</p>
  <div class="grid2">
    <div class="card panel">
      <h3 style="margin-top:0">Error esperado de la interfaz</h3>
      <p class="note">Más corto es mejor. Es la métrica que separa los complejos; el iptm no lo hace.</p>
      {cx_chart}
    </div>
    <div class="card panel">
      <h3 style="margin-top:0">Tamaño de la interfaz</h3>
      <p class="note">Contactos a menos de 5 Å. Más grande no es mejor.</p>
      {itf_chart}
    </div>
  </div>
  <div class="card panel">
    <h3 style="margin-top:0">Cada candidato contra su mejor socio</h3>
    {cx_tab}
    <details class="tv"><summary>Tamaño de las interfaces contra el factor B</summary>{itf_tab}</details>
  </div>
  <div class="card panel">
    <h3 style="margin-top:0">Los tres complejos, superpuestos</h3>
    <p class="small">Superpuestos sobre los 308 carbonos alfa del dominio proteasa del factor B y girando sobre el mismo eje, de modo que las posiciones son comparables. El punto ámbar es el residuo P1 y el verde el Asp277 del bolsillo: en 031639 casi se tocan, en los otros dos quedan separados.</p>
    <img src="assets/modelos3d_tres_complejos.gif" alt="Los tres complejos Kunitz superpuestos sobre el dominio proteasa del factor B, girando en paralelo" class="fig" loading="lazy">
  </div>
</section>

<section id="constructos">
  <h2>Constructos y producción</h2>
  <p class="lede">{co_nota}</p>
  <div class="card panel">{co_tab}</div>
  <div class="grid2">
    <div class="card panel">
      <h3 style="margin-top:0">El pedido</h3>
      {pedido_tab}
    </div>
    <div class="card panel">
      <h3 style="margin-top:0">Lo que hay que saber del pedido</h3>
      <p class="small">{pedido_nota}</p>
    </div>
  </div>
</section>

<section id="entradas">
  <h2>Datos de entrada</h2>
  <p class="lede">Buena parte del proyecto descansa en datos propios todavía no publicados.</p>
  <ul class="plain">{entradas}</ul>
</section>

<section id="pendientes">
  <h2>Lo que falta resolver</h2>
  {pendientes}
</section>

<section id="decisiones">
  <h2>Decisiones abiertas</h2>
  <ul class="small">{abiertas}</ul>
  <details class="small"><summary>Decisiones resueltas ({n_resueltas})</summary><ul>{resueltas}</ul></details>
</section>

<footer>
  Construida desde el repositorio por <code>scripts/build_dashboard.py</code> a partir de <code>dashboard/estado.json</code>, en cada push a <code>main</code>.
  <a href="{repo}">Repositorio</a> · <a href="{protocolo}">Protocolo computacional</a>
</footer>
</main>
<div id="tip" role="tooltip"></div>
<script>
(function () {{
  var tip = document.getElementById('tip');
  function show(e) {{
    var g = e.target.closest('[data-tip]'); if (!g) return;
    tip.textContent = g.getAttribute('data-tip'); tip.style.opacity = 1;
    var r = g.getBoundingClientRect();
    var x = e.clientX || (r.left + r.width / 2), y = e.clientY || r.top;
    tip.style.left = Math.min(x + 12, window.innerWidth - 290) + 'px'; tip.style.top = (y - 34) + 'px';
  }}
  function hide() {{ tip.style.opacity = 0; }}
  document.querySelectorAll('[data-tip]').forEach(function (g) {{
    g.addEventListener('mousemove', show); g.addEventListener('focus', show);
    g.addEventListener('mouseleave', hide); g.addEventListener('blur', hide);
  }});
}})();
</script>
</body>
</html>
"""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()
    d = json.loads(DATA.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "index.html").write_text(build(d), encoding="utf-8")
    shutil.copy(DATA, args.out / "estado.json")
    if ASSETS.is_dir():
        shutil.copytree(ASSETS, args.out / "assets", dirs_exist_ok=True)
    (args.out / ".nojekyll").touch()
    print(f"OK: {args.out / 'index.html'}")


if __name__ == "__main__":
    main()
