"""Pixel sprites for ingredients and sandwiches, the same art as web/prototype.html, drawn as SVG.

Each sprite is a grid of characters: X = the ingredient's color, o = a lighter highlight, d = a darker outline,
H = gray (a jar lid), . = transparent. icon() is the ingredient's category icon in its own color; sandwich()
stacks layer sprites bottom to top (bread, condiments, proteins, cheese, produce, top bread) like the prototype.
"""
import base64

INK = "#2b2140"

ICONS = {
    'bread': [
        '............',
        '...dddddd...',
        '.ddXXXXXXdd.',
        'dXXoXXXXoXXd',
        'dXXXXXXXXXXd',
        'dXXXXXoXXXXd',
        'dXXXXXXXXXXd',
        'dXXXXXXXXXXd',
        '.dddddddddd.',
        '............',
    ],
    'protein': [
        '............',
        '...dddddd...',
        '..dXXXXXXd..',
        '.dXXoXXoXXd.',
        '.dXoXXXXXXd.',
        '.dXXXXoXXXd.',
        '.dXXoXXXXXd.',
        '..dXXXXXXd..',
        '...dddddd...',
        '............',
    ],
    'cheese': [
        '............',
        '.........dd.',
        '......ddXXd.',
        '...ddXXXXXd.',
        '.ddXXXXXXXd.',
        'dXXoXXXoXXd.',
        'dXXXXXXXXXd.',
        'dXoXXXXXoXd.',
        'ddddddddddd.',
        '............',
    ],
    'condiment': [
        '....dddd....',
        '....dHHd....',
        '...dddddd...',
        '..dXXXXXXd..',
        '..dXoXXXXd..',
        '..dXoXXXXd..',
        '..dXXXXXXd..',
        '..dXXXXXXd..',
        '...dddddd...',
        '............',
    ],
    'produce': [
        '.........dd.',
        '.......ddXd.',
        '.....ddXXXd.',
        '...ddXXoXd..',
        '..dXXXoXXd..',
        '.dXXXoXXd...',
        '.dXXoXXd....',
        '.dXoddd.....',
        '.dd.........',
        'd...........',
    ],
}

LAYERS = {
    'top': [
        '.....dddddddddd.....',
        '...ddXXXoXXXXoXXXdd.',
        '..dXXXXXXXXoXXXXXXd.',
        '.dXXXXXXXXXXXXXXXXd.',
        'dXXXXXXXXXXXXXXXXXXd',
    ],
    'bread': [
        'dXXXXXXXXXXXXXXXXXXd',
        'dXXXXXXXXXXXXXXXXXXd',
        '.dddddddddddddddddd.',
    ],
    'protein': [
        '.dXXXd..dXXXXd.dXXd.',
        'dXXoXXXXXXoXXXXXXXXd',
        '.dddddddddddddddddd.',
    ],
    'cheese': [
        'dXXXXXXXXXXXXXXXXXXd',
        'dXXoXXXXXXXXoXXXXXXd',
        '.dXd...dXd.....dXd..',
    ],
    'condiment': [
        '..dXXXXXXXXXXXXXXd..',
        '.dXXXoXXXXXXXoXXXXd.',
    ],
    'produce': [
        'dXd.dXXd.dXd..dXXd.d',
        'dXXXXoXXXXXXXXoXXXXd',
        '.ddddddddddddddddddd',
    ],
}

COLORS = {
    'ciabatta': '#d9a35b',
    'baguette': '#c98a3f',
    'turkey': '#e8c4a0',
    'bacon': '#c0473a',
    'soppressata': '#a33a3a',
    'mortadella': '#f0a3a8',
    'sesame tuna salad': '#d8c79a',
    'roast beef': '#8a3b32',
    'prosciutto': '#e07a7a',
    'house smoked ham': '#e89a8a',
    'chorizo cantimpalo': '#b8402e',
    'pecan chicken salad': '#e3cf9c',
    'sous vide egg': '#f5d142',
    'manchego': '#f0dc9a',
    'cheddar': '#f2a93b',
    'double-cream brie': '#f6efd8',
    'comte': '#eccb6a',
    'chevre': '#f4f4ea',
    'mozzarella': '#f1efe2',
    'gruyere': '#e8c262',
    'brillat-savarin': '#faf3dc',
    'truffle shuffle': '#ece2c4',
    'taleggio': '#f0d58c',
    'stilton': '#e6dcc0',
    'cambozola': '#f3ead0',
    'roquefort': '#dfe3d6',
    'tomato jam': '#c8352e',
    'mayonnaise': '#f6f0d0',
    'dijonnaise': '#e6c65a',
    'house mustard': '#d6a92a',
    'fig jam': '#7a3556',
    'cranberry chutney': '#a3203a',
    'quince paste': '#d9822b',
    'harissa': '#b52a1e',
    'tomato-garlic confit': '#d24b33',
    'honey': '#f2b51e',
    'dijon mustard': '#d9b23a',
    'butter': '#f7e08a',
    'olive oil': '#a8b23a',
    'sriracha': '#e2321f',
    'balsamic': '#4a2230',
    'red wine vinegar': '#8c2a3a',
    'avocado': '#7fb04a',
    'pickled onion': '#c25a9e',
    'romaine': '#6fbf55',
    'giardiniera': '#e5a83a',
    'jalapeno': '#3f8f3a',
    'pickled carrot': '#f08a2a',
    'cucumber': '#4f9a4a',
    'cilantro': '#3f9a3a',
    'greens': '#4a8f3e',
    'arugula': '#3d7f3a',
}

CATEGORY_OF = {}   # filled in by set_categories(); ingredient -> category


def set_categories(ing):
    """ing: a DataFrame indexed by ingredient with a 'category' column (generator.load_ingredients())."""
    CATEGORY_OF.update(ing["category"].to_dict())


def _mix(hex_color, target, t):
    a, b = int(hex_color[1:], 16), int(target[1:], 16)
    ch = lambda x, s: (x >> s) & 255
    return "#" + "".join(f"{round(ch(a, s) + (ch(b, s) - ch(a, s)) * t):02x}" for s in (16, 8, 0))


def _rects(grid, base, oy=0):
    pal = {"X": base, "o": _mix(base, "#ffffff", 0.4), "d": _mix(base, INK, 0.6), "H": "#8d8f9a"}
    return "".join(f'<rect x="{x}" y="{y + oy}" width="1" height="1" fill="{pal[c]}"/>'
                   for y, row in enumerate(grid) for x, c in enumerate(row) if c != ".")


def _svg(w, h, body, px=None):
    """px: the width the sprite is shown at. Giving the SVG that size (not only a viewBox) means the browser never
    has to scale it: Safari drew size-less SVGs at their raw 12-pixel size inside the bigger box."""
    size = f'width="{px}" height="{round(px * h / w, 2)}" ' if px else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" {size}viewBox="0 0 {w} {h}" preserveAspectRatio="xMidYMax meet" '
            f'shape-rendering="crispEdges">{body}</svg>')


def _uri(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def color(name):
    return COLORS.get(name, "#cccccc")


def icon_uri(name, category=None, px=None):
    grid = ICONS[category or CATEGORY_OF.get(name, "condiment")]
    return _uri(_svg(len(grid[0]), len(grid), _rects(grid, color(name)), px))


# Streamlit strips width/style attributes from HTML in st.markdown, so sizes are CSS classes (w18, w36, ...)
SIZES = (18, 36, 40, 84, 120, 132, 160, 240)


def size_css():
    return "".join(f"img.w{n}{{width:{n}px;height:auto}}" for n in SIZES)


def icon(name, size=40, category=None, cls="sprite"):
    return f'<img class="{cls} w{size}" src="{icon_uri(name, category, size)}" alt="">'


def sandwich_uri(bread, fillings, px=None):
    """bread: an ingredient name (or None); fillings: other ingredient names in any order."""
    order = {"condiment": 0, "protein": 1, "cheese": 2, "produce": 3}
    fill = sorted((n for n in fillings if CATEGORY_OF.get(n) in order), key=lambda n: order[CATEGORY_OF[n]])
    grids = ([(LAYERS["bread"], bread)] if bread else []) + [(LAYERS[CATEGORY_OF[n]], n) for n in fill] \
        + ([(LAYERS["top"], bread)] if bread else [])
    h = sum(len(g) - 1 for g, _ in grids) + 2
    y, body = h, ""
    for g, n in grids:
        y -= len(g) - 1
        body += _rects(g, color(n), y - 1)
    return _uri(_svg(20, h, body, px))


def sandwich(bread, fillings, width=160, cls="sprite stack"):
    return f'<img class="{cls} w{width}" src="{sandwich_uri(bread, fillings, width)}" alt="Pixel sandwich">'


def icon_image(name, scale=8, category=None):
    """The icon as a PIL image (for the browser tab icon, which can't be an SVG)."""
    from PIL import Image
    grid = ICONS[category or CATEGORY_OF.get(name, "condiment")]
    base = color(name)
    pal = {"X": base, "o": _mix(base, "#ffffff", 0.4), "d": _mix(base, INK, 0.6), "H": "#8d8f9a"}
    img = Image.new("RGBA", (len(grid[0]), len(grid)), (0, 0, 0, 0))
    for y, row in enumerate(grid):
        for x, c in enumerate(row):
            if c != ".":
                img.putpixel((x, y), tuple(int(pal[c][i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    return img.resize((img.width * scale, img.height * scale), Image.NEAREST)


def pill_css(key, names, size=40):
    """CSS that puts each ingredient's icon on its st.pills button (buttons are in the same order as names)."""
    return "".join(
        f'.st-key-{key} :is([data-baseweb="button-group"], [role="toolbar"], [role="radiogroup"]) > button:nth-of-type({i})::before'
        f'{{background-image:url("{icon_uri(n, px=44)}")}}' for i, n in enumerate(names, 1))
