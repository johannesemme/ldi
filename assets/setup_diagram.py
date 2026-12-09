"""Generate the experiment setup diagram for the README (light and dark versions).

    uv run python assets/setup_diagram.py

Writes assets/setup-light.svg and assets/setup-dark.svg. The README shows the one
matching the reader's GitHub theme via <picture>.
"""

from pathlib import Path

W, H = 1300, 700
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

PALETTES = {
    "light": {
        "bg": "#ffffff", "frame": "#e5e7eb", "text": "#0f172a", "muted": "#64748b",
        "card": "#ffffff", "card_stroke": "#e2e8f0", "shadow": "#0f172a", "shadow_op": "0.07",
        "arrow": "#94a3b8",
        "cloud_fill": "#eff6ff", "cloud_stroke": "#bfdbfe", "cloud": "#2563eb",
        "local_fill": "#ecfdf5", "local_stroke": "#a7f3d0", "local": "#059669",
        "prompt_fill": "#fdf2f8", "prompt": "#db2777",
        "astra": "#7c3aed", "sonnet": "#d97706", "gemma": "#059669", "gold": "#eab308",
        "chip": "#f1f5f9",
    },
    "dark": {
        "bg": "#0d1117", "frame": "#30363d", "text": "#e6edf3", "muted": "#8b949e",
        "card": "#161b22", "card_stroke": "#30363d", "shadow": "#000000", "shadow_op": "0.5",
        "arrow": "#6e7681",
        "cloud_fill": "#0c1d33", "cloud_stroke": "#1f3b63", "cloud": "#58a6ff",
        "local_fill": "#0b2418", "local_stroke": "#1a4d33", "local": "#3fb950",
        "prompt_fill": "#2a1220", "prompt": "#f778ba",
        "astra": "#a78bfa", "sonnet": "#f0a043", "gemma": "#3fb950", "gold": "#facc15",
        "chip": "#21262d",
    },
}


def star(cx: float, cy: float, r: float, fill: str) -> str:
    import math
    pts = []
    for i in range(10):
        rad = r if i % 2 == 0 else r * 0.45
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{cx + rad * math.cos(a):.1f},{cy + rad * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}"/>'


def card(p, x, y, w, h, title, sub, accent, sub2=None, icon=""):
    s = (f'<g filter="url(#shadow)"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" '
         f'fill="{p["card"]}" stroke="{p["card_stroke"]}"/></g>'
         f'<rect x="{x}" y="{y + 14}" width="5" height="{h - 28}" rx="2.5" fill="{accent}"/>')
    tx = x + 24
    s += icon
    if sub2:
        s += (f'<text x="{tx}" y="{y + h / 2 - 12}" class="t">{title}</text>'
              f'<text x="{tx}" y="{y + h / 2 + 10}" class="s">{sub}</text>'
              f'<text x="{tx}" y="{y + h / 2 + 30}" class="s">{sub2}</text>')
    else:
        s += (f'<text x="{tx}" y="{y + h / 2 - 3}" class="t">{title}</text>'
              f'<text x="{tx}" y="{y + h / 2 + 19}" class="s">{sub}</text>')
    return s


def dot(p, x, y, color, label):
    return (f'<circle cx="{x}" cy="{y}" r="11" fill="{color}"/>'
            f'<text x="{x}" y="{y + 4.5}" text-anchor="middle" font-size="13" font-weight="700" '
            f'fill="{p["bg"]}">{label}</text>')


def arrow(d, p, dashed=False):
    dash = ' stroke-dasharray="6 6"' if dashed else ""
    return (f'<path d="{d}" fill="none" stroke="{p["arrow"]}" stroke-width="2.2" '
            f'stroke-linecap="round"{dash} marker-end="url(#head)"/>')


def svg(p: dict) -> str:
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" '
             f'height="{H}" font-family="{FONT}">')
    o.append(f"""<defs>
  <marker id="head" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M1,1 L9,5 L1,9 z" fill="{p['arrow']}"/>
  </marker>
  <filter id="shadow" x="-10%" y="-10%" width="120%" height="140%">
    <feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="{p['shadow']}" flood-opacity="{p['shadow_op']}"/>
  </filter>
  <style>
    .t {{ font-size: 17px; font-weight: 650; fill: {p['text']}; }}
    .s {{ font-size: 13.5px; fill: {p['muted']}; }}
    .lane {{ font-size: 12.5px; font-weight: 700; letter-spacing: 1.6px; }}
    .lanes {{ font-size: 13px; fill: {p['muted']}; }}
  </style>
</defs>""")
    o.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="20" fill="{p["bg"]}" '
             f'stroke="{p["frame"]}"/>')

    # Title
    o.append(f'<text x="40" y="56" font-size="25" font-weight="700" fill="{p["text"]}">'
             f'How the summarisation experiment works</text>')
    o.append(f'<text x="40" y="82" class="s">Same 96 documents · same Danish prompt · '
             f'one blind judge</text>')

    # Lanes
    o.append(f'<rect x="280" y="112" width="600" height="250" rx="18" fill="{p["cloud_fill"]}" '
             f'stroke="{p["cloud_stroke"]}"/>')
    o.append(f'<text x="302" y="140" class="lane" fill="{p["cloud"]}">CLOUD</text>'
             f'<text x="364" y="140" class="lanes">reads the original document</text>')
    o.append(f'<rect x="280" y="412" width="600" height="230" rx="18" fill="{p["local_fill"]}" '
             f'stroke="{p["local_stroke"]}"/>')
    o.append(f'<text x="302" y="440" class="lane" fill="{p["local"]}">LOCAL</text>'
             f'<text x="362" y="440" class="lanes">runs on a Mac mini M4 · 16 GB</text>')

    # Prompt strip behind the three models
    o.append(f'<rect x="560" y="152" width="304" height="446" rx="18" fill="none" '
             f'stroke="{p["prompt"]}" stroke-width="1.8" stroke-dasharray="7 6"/>')
    o.append(f'<rect x="582" y="371" width="260" height="32" rx="16" fill="{p["prompt_fill"]}" '
             f'stroke="{p["prompt"]}" stroke-width="1.2"/>')
    o.append(f'<text x="712" y="392" text-anchor="middle" font-size="12.5" font-weight="700" '
             f'letter-spacing="0.6" fill="{p["prompt"]}">SAME PROMPT · MAX 300 WORDS</text>')

    # Documents card with a stack of pages
    o.append(f'<g filter="url(#shadow)"><rect x="40" y="215" width="200" height="290" rx="16" '
             f'fill="{p["card"]}" stroke="{p["card_stroke"]}"/></g>')
    for i, (dx, dy) in enumerate([(16, -12), (8, -6), (0, 0)]):
        x0, y0 = 108 + dx, 262 + dy
        o.append(f'<rect x="{x0}" y="{y0}" width="54" height="70" rx="6" fill="{p["card"]}" '
                 f'stroke="{p["muted"]}" stroke-width="1.6"/>')
        if i == 2:
            for k, ln in enumerate([30, 38, 24, 34]):
                o.append(f'<rect x="{x0 + 9}" y="{y0 + 14 + k * 12}" width="{ln}" height="4" '
                         f'rx="2" fill="{p["muted"]}" opacity="0.55"/>')
    o.append(f'<text x="140" y="378" text-anchor="middle" font-size="44" font-weight="800" '
             f'fill="{p["text"]}">96</text>')
    o.append(f'<text x="140" y="404" text-anchor="middle" class="s">Danish household</text>'
             f'<text x="140" y="423" text-anchor="middle" class="s">documents</text>')
    for i, label in enumerate(["PDF", "Image", "Web", "Word"]):
        cx = 62 + (i % 2) * 82
        cy = 446 + (i // 2) * 28
        o.append(f'<rect x="{cx}" y="{cy}" width="74" height="22" rx="11" fill="{p["chip"]}"/>'
                 f'<text x="{cx + 37}" y="{cy + 15.5}" text-anchor="middle" font-size="12" '
                 f'font-weight="600" fill="{p["muted"]}">{label}</text>')

    # Step cards
    o.append(card(p, 305, 168, 210, 150, "Original file", "sent as-is", p["cloud"],
                  sub2="web pages &amp; Word → PDF"))
    o.append(card(p, 305, 462, 210, 150, "Text extraction", "Marker · MinerU", p["local"],
                  sub2="document → text"))

    # Model cards
    o.append(card(p, 578, 166, 268, 76, "GPT-6.2 Astra", "reasoning effort high", p["astra"]))
    o.append(card(p, 578, 268, 268, 76, "Claude Sonnet 5.5", "the target to beat", p["sonnet"]))
    o.append(card(p, 578, 500, 268, 76, "Gemma 4 12B", "via Ollama · the experiment", p["gemma"]))

    # Output cards
    gt_icon = star(1050, 204, 10, p["gold"])
    o.append(card(p, 906, 166, 168, 76, "Ground truth", "Astra's summary", p["gold"],
                  icon=gt_icon))
    o.append(card(p, 906, 268, 168, 76, "Summary", "from Sonnet", p["sonnet"]))
    o.append(card(p, 906, 500, 168, 76, "Summary", "from Gemma", p["gemma"]))

    # Judge card
    jx, jy, jw, jh = 1104, 236, 170, 300
    o.append(f'<g filter="url(#shadow)"><rect x="{jx}" y="{jy}" width="{jw}" height="{jh}" '
             f'rx="16" fill="{p["card"]}" stroke="{p["astra"]}" stroke-width="2"/></g>')
    cx = jx + jw / 2
    # balance scale icon
    o.append(f'<g stroke="{p["astra"]}" stroke-width="2.4" stroke-linecap="round" fill="none">'
             f'<line x1="{cx}" y1="{jy + 26}" x2="{cx}" y2="{jy + 70}"/>'
             f'<line x1="{cx - 30}" y1="{jy + 34}" x2="{cx + 30}" y2="{jy + 34}"/>'
             f'<line x1="{cx - 16}" y1="{jy + 72}" x2="{cx + 16}" y2="{jy + 72}"/>'
             f'<path d="M{cx - 30},{jy + 34} L{cx - 40},{jy + 54} L{cx - 20},{jy + 54} Z"/>'
             f'<path d="M{cx + 30},{jy + 34} L{cx + 20},{jy + 54} L{cx + 40},{jy + 54} Z"/></g>')
    o.append(f'<text x="{cx}" y="{jy + 108}" text-anchor="middle" class="t">Astra as judge</text>')
    for k, line in enumerate(["Doesn't know which", "model wrote which", "summary"]):
        o.append(f'<text x="{cx}" y="{jy + 134 + k * 19}" text-anchor="middle" class="s">'
                 f'{line}</text>')
    for k in range(5):
        o.append(star(cx - 48 + k * 24, jy + 208, 9, p["gold"]))
    o.append(f'<text x="{cx}" y="{jy + 240}" text-anchor="middle" font-size="15" '
             f'font-weight="700" fill="{p["text"]}">Score 1–5</text>')
    o.append(f'<text x="{cx}" y="{jy + 262}" text-anchor="middle" class="s">How close to</text>'
             f'<text x="{cx}" y="{jy + 280}" text-anchor="middle" class="s">the ground truth?</text>')

    # Arrows: documents -> steps
    o.append(arrow("M240,320 C272,320 272,243 301,243", p))
    o.append(arrow("M240,410 C272,410 272,537 301,537", p))
    # steps -> models
    o.append(arrow("M515,232 C548,232 548,204 574,204", p))
    o.append(arrow("M515,256 C548,256 548,306 574,306", p))
    o.append(arrow("M515,537 C545,537 545,538 574,538", p))
    # models -> outputs
    o.append(arrow("M846,204 L902,204", p))
    o.append(arrow("M846,306 L902,306", p))
    o.append(arrow("M846,538 L902,538", p))
    # outputs -> judge
    o.append(arrow(f"M1074,204 C1090,204 1088,290 {jx - 4},290", p))
    o.append(arrow(f"M1074,306 C1090,306 1088,386 {jx - 4},386", p))
    o.append(arrow(f"M1074,538 C1092,538 1088,470 {jx - 4},470", p))
    # anonymised badges on the candidate arrows
    o.append(dot(p, 1086, 350, p["muted"], "?"))
    o.append(dot(p, 1086, 506, p["muted"], "?"))

    o.append("</svg>")
    return "\n".join(o)


def main() -> None:
    here = Path(__file__).resolve().parent
    for name, pal in PALETTES.items():
        (here / f"setup-{name}.svg").write_text(svg(pal))
        print(f"wrote assets/setup-{name}.svg")


if __name__ == "__main__":
    main()
