"""Helpers for a layout script (output/build/<name>.py), which writes output/<name>.json and renders it.

Run the script from the repository root:

    import sys
    sys.path.insert(0, 'tools')
    from layout import Figure

    f = Figure('CS')
    m = f.place('M1', 'NMOS', 'gate', (60.0, 150.0))            # the pin named "gate" lands on the point
    f.wire((40.0, 150.0), m['gate'])
    f.terminal('TI', (40.0, 150.0), (-1, 0), 'V_IN')            # ring on the wire end, label on its outer side
    f.gnd('G1', m['source'])
    f.beside('M_1', m['drain'][0], m['gate'][1])                # device label 3 pt from the lead
    f.finish()

A symbol is placed by the point that one of its named pins must reach (palette/pins.json). place()
returns all its pins, so the wires follow from the pins and every wire end lands on one. The label
helpers keep the 3 pt gaps of rules.md. Each returns the box (x0, x1, y0, y1) of the label it placed:
left, right, top and bottom, as the renderer measures it. terminal() returns the centre of its ring,
and the box of its label is the attribute label of that point. finish() writes the layout JSON and
runs tools/render.py, which draws the SVG and prints its checks.

A size of a symbol comes from the palette and is never typed into a script. pins() of
tools/render.py gives the pins of a symbol, also of one that is not placed, and reach() gives how
far its drawing reaches from a pin.

Label text: "_" starts a subscript, which runs to the next "|" or space. "~" starts letters under a
bar, which run to the next "|" or "_". Examples: "V_OUT", "C_1|/N", "~EN".
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
sys.path.insert(0, HERE)
import render as R                                  # noqa: E402

GAP = 3.0                # pt between a label and what it names (rules.md 22, 23, 31, 33)
HALF = 1.5               # pt, half the wire width (rules.md 9)
STUB = 13.5              # pt, the wire to a GND (rules.md 8)
RING_OUT = 4.742         # pt from the centre of a Voltage Node to its outer edge
DOT_OUT = R.DOT_D / 2    # pt from the centre of a junction dot to its edge (rules.md 15)
if not os.path.exists(os.path.join(HERE, 'glyphs.json')):
    sys.exit('tools/glyphs.json is missing. Run: python3 tools/make_glyphs.py')
G = json.load(open(os.path.join(HERE, 'glyphs.json')))


def runs(text):
    """The runs of a label, from its text."""
    out, kind, cur = [], 'main', ''
    for ch in text:
        if ch in '_~' or (ch == '|' and kind != 'main') or (ch == ' ' and kind == 'sub'):
            if cur:
                out.append([cur, kind])
            cur, kind = (' ' if ch == ' ' else ''), {'_': 'sub', '~': 'bar'}.get(ch, 'main')
        else:
            cur += ch
    if cur:
        out.append([cur, kind])
    return out


def box(text, size=None):
    """The box (x0, x1, y0, y1) of a label as the renderer measures it, with its left edge at 0 and
    its capitals centred on 0."""
    lab = dict(runs=runs(text), x=0.0, y=0.0, align='left')
    if size:
        lab['size'] = size
    return R.label_glyphs(lab, G)[1]


def reach(kind, pin, flip=False, rot=0):
    """How far the drawing of a symbol reaches from one of its pins, line width included, as
    dict(left=, right=, up=, down=) in pt. It is measured on the palette SVG with the flip and the
    turn applied, so a script does not copy a size. Example: a name stands 3 pt to the right of
    an open blade at x + reach('Switch', 'left', rot=90)['right'] + GAP."""
    sym = dict(type=kind, left=0.0, top=0.0, flip=flip, rot=rot)
    fig = R.Fig()
    R.place_symbol(fig, sym, R.palette_table())
    x, y = R.pins(sym)[pin]
    xs, ys = [p[0] for p in fig.pts], [p[1] for p in fig.pts]
    return dict(left=round(x - min(xs), 4), right=round(max(xs) - x, 4), up=round(y - min(ys), 4), down=round(max(ys) - y, 4))


class Ring(tuple):
    """The centre (x, y) of a placed Voltage Node. label is the box of the label beside the ring, or
    None for a ring without a label."""
    label = None


class Figure:
    def __init__(self, name, title=None, out=None, frame=None, rotate=0):
        """name is the file name without its ending, and out is the folder, output/ by default."""
        self.name, self.title, self.out = name, title or name, out or os.path.join(ROOT, 'output')
        self.frame, self.rotate = frame, rotate
        self.symbols, self.wires, self.dots, self.labels, self.blocks, self.edge_ends = [], [], [], [], [], []

    # ---- symbols ---------------------------------------------------------------------------
    def place(self, sid, kind, pin, at, flip=False, rot=0):
        """Put the pin named `pin` of a symbol on the point `at`. Returns all its pins as points."""
        sym = dict(id=sid, type=kind, left=0.0, top=0.0, flip=flip)
        if rot:
            sym['rot'] = rot
        x, y = R.pins(sym)[pin]
        sym['left'], sym['top'] = round(at[0] - x, 4), round(at[1] - y, 4)
        self.symbols.append(sym)
        return {k: (round(px, 4), round(py, 4)) for k, (px, py) in R.pins(sym).items()}

    def terminal(self, sid, end, way, text=None, side=None, colour=None):
        """Voltage Node whose ring touches the wire end (rules.md 16). `way` is the direction in which
        the wire runs into it: (1, 0) right, (-1, 0) left, (0, 1) down, (0, -1) up. `text` is its label,
        3 pt beside the ring (rules.md 23): on the outer side of a lying wire, or on `side`, +1 for the
        right and -1 for the left. Returns the centre of the ring, a point whose attribute label
        holds the box of the label."""
        pin = {(1, 0): 'left', (-1, 0): 'right', (0, 1): 'top', (0, -1): 'bottom'}[tuple(way)]
        c = Ring(self.place(sid, 'Voltage Node', pin, end)['centre'])
        if text:
            side = side or way[0] or 1
            c.label = self.label(text, c[0] + side * (RING_OUT + GAP), c[1], 'left' if side > 0 else 'right', colour=colour)
        return c

    def gnd(self, sid, pin):
        """GND on a 13.5 pt wire below a pin (rules.md 8)."""
        end = (pin[0], round(pin[1] + STUB, 4))
        self.wire(pin, end)
        self.place(sid, 'GND', 'pin', end)

    def vdd(self, sid, pin):
        """VDD directly on a pin (rules.md 8)."""
        self.place(sid, 'VDD', 'pin', pin)

    def block(self, bid, text, left, top, width, height):
        """Circuit function without a palette symbol (rules.md 30). left, top, width and height give
        the centre line of its outline. The renderer draws the outline and centres the name in it."""
        self.blocks.append(dict(id=bid, left=round(left, 4), top=round(top, 4), width=round(width, 4),
                                height=round(height, 4), runs=runs(text)))

    # ---- wires and dots --------------------------------------------------------------------
    def wire(self, a, b, diagonal=False):
        """One wire from a to b. Only the two wires of a cross-coupling X are diagonal (rules.md 10)."""
        assert diagonal or a[0] == b[0] or a[1] == b[1], ('not horizontal or vertical', a, b)
        if tuple(a) != tuple(b):
            self.wires.append([round(a[0], 4), round(a[1], 4), round(b[0], 4), round(b[1], 4)])

    def path(self, *pts):
        """Wires through the points in turn, each one horizontal or vertical."""
        for a, b in zip(pts, pts[1:]):
            self.wire(a, b)

    def dot(self, p):
        """Junction dot where three or more branches meet (rules.md 15)."""
        self.dots.append([round(p[0], 4), round(p[1], 4)])

    # ---- labels ----------------------------------------------------------------------------
    def label(self, text, x, y, align='left', size=None, colour=None):
        """Label with its left or right edge at x and its capitals centred on y. Returns its box
        (x0, x1, y0, y1): left, right, top and bottom, as the renderer measures it. colour, written
        as '#rrggbb', is for a name on a step-by-step HTML page (rules.md 17). Every label helper
        takes it, and a label without it is black."""
        lab = dict(runs=runs(text), x=round(x, 4), y=round(y, 4), align=align)
        if size:
            lab['size'] = size
        if colour:
            lab['colour'] = colour
        self.labels.append(lab)
        return R.label_glyphs(lab, G)[1]

    def beside(self, text, x, y, side=1, colour=None):
        """Label 3 pt from a vertical wire or lead at x, centred on y: a device label (rules.md 22) or
        the name of a node (rules.md 31). side is +1 for the right and -1 for the left."""
        return self.label(text, x + side * (HALF + GAP), y, 'left' if side > 0 else 'right', colour=colour)

    def above(self, text, x, y, colour=None):
        """Name of a node 3 pt above a horizontal wire at y, with its left edge at x (rules.md 31)."""
        return self.label(text, x, y - HALF - GAP - box(text)[3], colour=colour)

    def below(self, text, x, y, colour=None):
        """Label 3 pt below a horizontal wire at y, with its left edge at x."""
        return self.label(text, x, y + HALF + GAP - box(text)[2], colour=colour)

    def centred(self, text, xc, y, colour=None):
        """Label centred across on xc, with its capitals centred on y."""
        b = box(text)
        return self.label(text, xc - (b[1] - b[0]) / 2, y, colour=colour)

    # ---- currents --------------------------------------------------------------------------
    def arrow(self, sid, at, way, side=1, text=None, edge=HALF, colour=None):
        """Current Arrow beside a wire or a device body, with the name of its current on its outer
        side (rules.md 28). `at` is a point on the wire, or on the line of the leads of the device,
        and the middle of the arrow lies beside it. `way` is the direction in which the current
        counts as positive: (0, 1) down, (0, -1) up, (1, 0) right, (-1, 0) left. `side` is the side
        on which the arrow stands: +1 for the right of a standing wire or below a lying one, -1 for
        the left or above. `edge` is how far the wire or the body reaches from `at` towards the
        arrow: half the wire width, or reach() of the device for an arrow beside its body. The head
        keeps 3 pt from that edge, and the name `text` keeps 3 pt from the arrow. colour, written
        as '#rrggbb', is for the arrow and the name on a step-by-step HTML page (rules.md 17).
        Returns the box (x0, x1, y0, y1) around the arrow and its name."""
        way = tuple(way)
        sym = dict(id=sid, type='Current Arrow' if way == (0, 1) else 'Current Arrow H', left=0.0, top=0.0,
                   flip=way in ((-1, 0), (0, -1)))
        if way == (0, -1):
            sym['rot'] = 90                         # the lying arrow, flipped and turned, points up
        fig = R.Fig()
        R.place_symbol(fig, sym, R.palette_table())
        xs, ys = [p[0] for p in fig.pts], [p[1] for p in fig.pts]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)   # the drawing of the arrow in its own frame
        if way[1]:                                  # a standing arrow, beside a standing wire
            dx, dy = at[0] + side * (edge + GAP) - (x0 if side > 0 else x1), at[1] - (y0 + y1) / 2
        else:                                       # a lying arrow, over or under a lying wire
            dx, dy = at[0] - (x0 + x1) / 2, at[1] + side * (edge + GAP) - (y0 if side > 0 else y1)
        sym['left'], sym['top'] = round(dx, 4), round(dy, 4)
        if colour:
            sym['colour'] = colour
        self.symbols.append(sym)
        x0, x1, y0, y1 = x0 + dx, x1 + dx, y0 + dy, y1 + dy
        if text:
            if way[1]:
                b = self.label(text, (x1 if side > 0 else x0) + side * GAP, at[1], 'left' if side > 0 else 'right', colour=colour)
            else:
                t = box(text)
                b = self.centred(text, at[0], y1 + GAP - t[2] if side > 0 else y0 - GAP - t[3], colour=colour)
            x0, x1, y0, y1 = min(x0, b[0]), max(x1, b[1]), min(y0, b[2]), max(y1, b[3])
        return round(x0, 4), round(x1, 4), round(y0, 4), round(y1, 4)

    # ---- output ----------------------------------------------------------------------------
    def finish(self):
        """Write <name>.json into the output folder, render <name>.svg beside it and print the
        renderer's report."""
        spec = dict(name=self.title, symbols=self.symbols, wires=self.wires, dots=self.dots, labels=self.labels)
        for key in ('blocks', 'edge_ends', 'frame', 'rotate'):
            if getattr(self, key):
                spec[key] = getattr(self, key)
        os.makedirs(self.out, exist_ok=True)
        path = os.path.join(self.out, self.name + '.json')
        with open(path, 'w', encoding='utf8') as fh:
            json.dump(spec, fh, indent=1, ensure_ascii=False)
        done = subprocess.run([sys.executable, os.path.join(HERE, 'render.py'), path], cwd=ROOT, capture_output=True, text=True)
        print(done.stdout.strip() or done.stderr.strip())

    def picture(self, **marks):
        """Render a picture that an HTML page draws on (AGENTS.md, HTML pages). The script is the
        master of such a picture, so the layout JSON is removed again. A mark is a list of points of
        the picture that the page draws on, such as a current path or two corners of a box. Returns
        dict(viewBox=[x, y, width, height], marks=marks) with the points rounded to 0.001 pt, which
        write_marks() takes."""
        self.finish()
        os.remove(os.path.join(self.out, self.name + '.json'))
        svg = open(os.path.join(self.out, self.name + '.svg'), encoding='utf8').read()
        return dict(viewBox=[float(v) for v in svg.split('viewBox="')[1].split('"')[0].split()],
                    marks={k: [[round(x, 3), round(y, 3)] for x, y in v] for k, v in marks.items()})


def write_marks(path, note, **tables):
    """Write the marks file of an HTML page, which the page loads with a script tag: the comment
    note and one JavaScript constant per table, each entry of a table on its own line. A table is
    a dict, such as CIR=dict(<name of a state>=<what picture() returned>, ...)."""
    with open(path, 'w', encoding='utf8') as fh:
        fh.write('/* %s */\n' % note)
        for name, table in tables.items():
            fh.write('const %s = {\n%s\n};\n' % (name, ',\n'.join(' %s: %s' % (json.dumps(k), json.dumps(v)) for k, v in table.items())))
