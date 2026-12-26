"""Dibuja la portada del perfil: una planta con los datos en el centro.

Uso: pip install fonttools && python portada/dibujar.py
"""
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).parent
OUT = HERE.parent / "assets"

# Los dos procesos históricos de copia de planos: diazo (claro) y cianotipo (oscuro).
THEMES = {
    "claro": dict(paper="#F6F7FC", wash="#DFE2F4", ink="#2A2C7C", soft="#5A5D99"),
    "oscuro": dict(paper="#102B4C", wash="#1D4473", ink="#EAF1F9", soft="#A9BFD8"),
}


class Face:
    def __init__(self, wdth, wght):
        font = TTFont(HERE / "fuente" / "MartianMono.ttf")
        self.font = instantiateVariableFont(font, {"wdth": wdth, "wght": wght})
        self.key = f"f{int(wdth)}{int(wght)}"
        self.cmap = self.font.getBestCmap()
        self.glyphs = self.font.getGlyphSet()
        self.advance = self.font["hmtx"]["a"][0]

    def outline(self, char):
        pen = SVGPathPen(self.glyphs, ntos=lambda v: str(round(v)))
        self.glyphs[self.cmap[ord(char)]].draw(pen)
        return pen.getCommands()


FACES = {"body": Face(80, 400), "strong": Face(80, 650), "display": Face(100, 700)}


def num(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def text_width(text, size, face="body"):
    return len(text) * FACES[face].advance * size / 1000


class Sheet:
    def __init__(self, width, theme, title, desc):
        self.width, self.theme, self.title, self.desc = width, theme, title, desc
        self.body, self.defs = [], {}

    def add(self, markup):
        self.body.append(markup)

    def rect(self, x, y, w, h, fill="none", stroke=None, sw=1.0, dash=None):
        attrs = f' stroke="{self.theme[stroke]}" stroke-width="{num(sw)}"' if stroke else ""
        attrs += f' stroke-dasharray="{dash}"' if dash else ""
        color = self.theme.get(fill, fill)
        self.add(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" fill="{color}"{attrs}/>')

    def path(self, points, stroke="ink", sw=1.0, fill="none", close=False):
        d = "M" + "L".join(f"{num(x)} {num(y)}" for x, y in points) + ("Z" if close else "")
        self.add(f'<path d="{d}" fill="{self.theme.get(fill, fill)}" stroke="{self.theme[stroke]}" stroke-width="{num(sw)}"/>')

    def text(self, x, y, text, size=12, face="body", color="ink", anchor="start", rotate=0):
        font = FACES[face]
        width = text_width(text, size, face)
        offset = {"start": 0, "middle": -width / 2, "end": -width}[anchor] * 1000 / size
        uses = []
        for index, char in enumerate(text):
            if char == " ":
                continue
            ref = f"{font.key}-{ord(char):x}"
            self.defs.setdefault(ref, font.outline(char))
            uses.append(f'<use href="#{ref}" x="{num(offset + index * font.advance)}"/>')
        turn = f" rotate({rotate})" if rotate else ""
        scale = size / 1000
        self.add(
            f'<g fill="{self.theme[color]}" transform="translate({num(x)} {num(y)}){turn} '
            f'scale({scale:.4f} {-scale:.4f})">{"".join(uses)}</g>'
        )

    def door(self, hinge, along, into, size, wall, fill):
        """Puerta sobre un muro: gira desde `along` (cerrada) hasta `into` (abierta)."""
        hx, hy = hinge
        closed = (hx + along[0] * size, hy + along[1] * size)
        opened = (hx + into[0] * size, hy + into[1] * size)
        cross = along[0] * into[1] - along[1] * into[0]
        ink = self.theme["ink"]
        self.add(
            f'<path d="M{num(hx)} {num(hy)}L{num(closed[0])} {num(closed[1])}" '
            f'stroke="{self.theme[fill]}" stroke-width="{num(wall + 1)}"/>'
            f'<path d="M{num(closed[0])} {num(closed[1])}A{num(size)} {num(size)} 0 0 {1 if cross > 0 else 0} '
            f'{num(opened[0])} {num(opened[1])}" fill="none" stroke="{ink}" stroke-width=".8"/>'
            f'<path d="M{num(hx)} {num(hy)}L{num(opened[0])} {num(opened[1])}" stroke="{ink}" stroke-width="2"/>'
        )

    def save(self, name, height):
        glyphs = "".join(f'<path id="{ref}" d="{d}"/>' for ref, d in sorted(self.defs.items()))
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {num(self.width)} {num(height)}" '
            f'width="{num(self.width)}" height="{num(height)}" role="img" aria-labelledby="t d">'
            f'<title id="t">{self.title}</title><desc id="d">{self.desc}</desc><defs>{glyphs}</defs>'
            f'<rect width="100%" height="100%" fill="{self.theme["paper"]}"/>{"".join(self.body)}</svg>\n'
        )
        (OUT / name).write_text(svg, encoding="utf-8", newline="\n")
        print(f"{name}: {num(self.width)}x{num(height)}, {len(svg) // 1024} KB")


TITLE = "Julián Restrepo"
CLAIM = "Trabajo con datos y construyo los sistemas que los usan."
AREAS = {
    "Datos": ["Modelado, limpieza y calidad", "ETL y gobernanza", "PostgreSQL, SQL Server"],
    "Análisis": ["Power BI, Excel avanzado", "Tableros e indicadores"],
    "Software": ["TypeScript, Node.js, Fastify", "Supabase, Vitest, Playwright"],
    "Interfaz": ["React, Next.js", "Astro, Tailwind CSS"],
    "Inteligencia artificial": ["Automatización de procesos", "Adopción con reglas claras"],
    "Infraestructura": ["Redes y equipos", "Nube, Docker, CI"],
}
FACTS = [
    ("Lugar", "Cali, Colombia"),
    ("Experiencia", "Más de 6 años con datos"),
    ("Sectores", "Financiero, jurídico, salud, comercial"),
]
DESC = (
    f"{CLAIM} Planta con los datos en el recinto central; todas las puertas abren hacia ellos. "
    + " ".join(f"{name}: {', '.join(items)}." for name, items in AREAS.items())
)
RIGHT, LEFT, DOWN, UP = (1, 0), (-1, 0), (0, 1), (0, -1)


def room(sheet, x, y, w, h, name, size=16, small=12.5, pad=16):
    """Recinto con su nombre arriba y sus herramientas abajo."""
    sheet.rect(x, y, w, h, stroke="ink", sw=1.8)
    sheet.text(x + pad, y + pad + size * .7, name, size, "strong")
    items = AREAS[name]
    for index, item in enumerate(items):
        assert text_width(item, small) <= w - pad, (name, item)
        sheet.text(x + pad, y + h - pad - (len(items) - 1 - index) * small * 1.5, item, small)


def wide(theme_name):
    sheet = Sheet(880, THEMES[theme_name], TITLE, DESC)
    x, y, w, h = 40, 158, 800, 430
    sheet.text(x - 3, 84, TITLE, 50, "display")
    sheet.text(x, 118, CLAIM, 15)
    cx, cy, cw, ch = x + 226, y + 126, 348, 180
    room(sheet, x, y, 400, 126, "Análisis")
    room(sheet, x + 400, y, 400, 126, "Software")
    room(sheet, x, cy, 226, h - 126, "Infraestructura")
    room(sheet, cx + cw, cy, 226, h - 126, "Interfaz")
    room(sheet, cx, cy + ch, cw, h - 126 - ch, "Inteligencia artificial")
    sheet.rect(x, y, w, h, stroke="ink", sw=3.4)
    sheet.rect(cx, cy, cw, ch, fill="wash", stroke="ink", sw=6)
    sheet.text(cx + 40, cy + 62, "Datos", 38, "display")
    for index, item in enumerate(AREAS["Datos"]):
        sheet.text(cx + 41, cy + 98 + index * 20, item, 13.5)
    leaf = 24
    sheet.door((cx + 104, cy), RIGHT, DOWN, leaf, 6, "wash")
    sheet.door((cx + cw - 80, cy), RIGHT, DOWN, leaf, 6, "wash")
    sheet.door((cx, cy + 114), DOWN, RIGHT, leaf, 6, "wash")
    sheet.door((cx + cw, cy + 114), DOWN, LEFT, leaf, 6, "wash")
    sheet.door((cx + cw - 80, cy + ch), RIGHT, UP, leaf, 6, "wash")
    top = y + h + 28
    cells = [190, 250, 360]
    sheet.rect(x, top, w, 50, stroke="ink", sw=1.6)
    for (key, value), cell in zip(FACTS, cells):
        if x > 40:
            sheet.path([(x, top), (x, top + 50)], sw=.8)
        sheet.text(x + 14, top + 20, key, 11.5, color="soft")
        sheet.text(x + 14, top + 38, value, 13, "strong")
        x += cell
    sheet.save(f"portada-{theme_name}.svg", top + 50 + 40)


def narrow(theme_name):
    """En móvil los datos ocupan una franja vertical y cada área abre hacia ella."""
    sheet = Sheet(400, THEMES[theme_name], TITLE, DESC)
    x, y, w = 22, 126, 356
    sheet.text(x - 1, 52, TITLE, 34, "display")
    sheet.text(x, 80, "Trabajo con datos y construyo", 14.5)
    sheet.text(x, 100, "los sistemas que los usan.", 14.5)
    core, each = 96, 94
    names = [name for name in AREAS if name != "Datos"]
    height = each * len(names)
    for index, name in enumerate(names):
        room(sheet, x + core, y + index * each, w - core, each, name, 16, 13, 20)
    sheet.rect(x, y, w, height, stroke="ink", sw=3)
    sheet.rect(x, y, core, height, fill="wash", stroke="ink", sw=5)
    sheet.text(x + 42, y + height - 18, "Datos", 38, "display", rotate=-90)
    sheet.text(x + 68, y + height - 18, "Modelado, limpieza, calidad, ETL", 13, rotate=-90)
    for index in range(len(names)):
        sheet.door((x + core, y + index * each + 38), DOWN, LEFT, 18, 5, "wash")
    top = y + height + 24
    sheet.rect(x, top, w, 122, stroke="ink", sw=1.6)
    sheet.path([(x, top + 34), (x + w, top + 34)], sw=.8)
    sheet.path([(x, top + 68), (x + w, top + 68)], sw=.8)
    for index, (key, value) in enumerate(FACTS):
        line = top + 22 + index * 34
        sheet.text(x + 12, line, key, 12.5, color="soft")
        first, _, rest = value.partition(", salud")
        sheet.text(x + w - 12, line, first + ("," if rest else ""), 12.5, "strong", anchor="end")
        if rest:
            sheet.text(x + w - 12, line + 19, "salud" + rest, 12.5, "strong", anchor="end")
    sheet.save(f"portada-movil-{theme_name}.svg", top + 122 + 22)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for theme in THEMES:
        wide(theme)
        narrow(theme)
