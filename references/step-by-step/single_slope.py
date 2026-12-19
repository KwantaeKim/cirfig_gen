"""Single-slope converter in its two states, and the inside of its counter, for the step-by-step page
single_slope.html beside this script.

Netlist of the converter
  I_REF   VDD -> ramp          the reference current charges the capacitor
  C_RAMP  ramp -> gnd
  SW      ramp -> gnd          reset switch, closed while EN is low, so it carries EN with a bar (rules.md 33)
  CMP     + on terminal V_IN, - on ramp, output cmp
  CNT     cmp -> terminal D_OUT, clocked from terminal CLK, enabled from terminal EN
          It is cleared while EN is low, and it counts the clock while EN and cmp are high.

States
  single_slope_count   SW open, for the time in which EN is high
  single_slope_reset   SW closed, for the time in which EN is low

One function builds both states from the same coordinates, so nothing moves when the page swaps one picture
for the other. The Switch Closed has the frame and the pins of the Switch.

Netlist of the counter, single_slope_counter, which the page shows as a zoom-in figure of the block CNT
  AND     terminal CMP, terminal CLK -> ck          the clock passes while the comparator output is high
  FF0..3  DFF QB, a ripple counter. In every flip-flop qb -> d, so q changes at each rising edge of clk.
          clk of FF0 is ck, and clk of each later flip-flop is qb of the one before it.
          q is on the terminal D_0 to D_3, where D_0 has the weight 1 and D_3 the weight 8.
          r of all four is on the terminal EN with a bar, so the count is cleared while EN is low.
The wire qb -> d of a flip-flop runs around its output terminal, because q lies between qb and d on the outline
and any other way crosses a wire (rules.md 13).

Run from the repository root: python3 references/step-by-step/single_slope.py
It writes the three SVGs beside this script, and single_slope.marks.js with the points that the page draws on.
This script is the master of the three pictures, so it does not keep their layout JSON.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', 'tools')))
from layout import Figure, GAP, HALF, RING_OUT, STUB, box, reach    # noqa: E402
from render import pins                                             # noqa: E402

X1, YR = 70.0, 110.0                                                # column of the current source and the capacitor, row of the node ramp
X2, XC = X1 + 70.0, X1 + 112.0                                      # column of the reset switch, input leads of the comparator
# sizes from the palette: the pins of a symbol in its frame, and how far a drawing reaches from a pin
CAP, SRC, FF, NODE = (pins(dict(type=kind)) for kind in ('Capacitor', 'Current Source', 'DFF QB', 'Voltage Node'))
LEN = CAP['right'][0] - CAP['left'][0]                              # the capacitor from pin to pin
SOURCE, PLATE = SRC['top'][0], CAP['left'][1]                       # from the axis of a current source and of a capacitor to the side of its frame
BLADE = reach('Switch', 'left', rot=90)['right']                    # the open blade of a standing switch reaches this far to the right of the contacts


def done(f, name, marks):
    """Render the figure. Returns its viewBox and the points that the page draws on."""
    f.finish()
    os.remove(os.path.join(HERE, name + '.json'))
    svg = open(os.path.join(HERE, name + '.svg'), encoding='utf8').read()
    return dict(viewBox=[float(v) for v in svg.split('viewBox="')[1].split('"')[0].split()],
                marks={k: [[round(x, 3), round(y, 3)] for x, y in v] for k, v in marks.items()})


def build(name, title, closed):
    """One state of the converter."""
    f = Figure(name, title=title, out=HERE)

    # reference current from VDD into the node ramp
    src = f.place('IR', 'Current Source', 'bottom', (X1, YR - STUB))
    vdd = (X1, round(src['top'][1] - STUB, 4))                     # the source has no lead, so a 13.5 pt wire brings VDD in from above
    f.wire(src['top'], vdd)
    f.vdd('VD', vdd)
    f.wire(src['bottom'], (X1, YR))
    f.label('I_REF', X1 - SOURCE - GAP, (src['top'][1] + src['bottom'][1]) / 2, 'right')

    # reset switch from ramp to GND. Only this symbol differs between the states.
    sw = f.place('SW', 'Switch Closed' if closed else 'Switch', 'left', (X2, YR + STUB), rot=90)
    yg = round(sw['right'][1] + STUB, 4)                            # GND level of both branches
    f.wire((X2, YR), sw['left'])
    f.wire(sw['right'], (X2, yg))
    f.place('G2', 'GND', 'pin', (X2, yg))
    f.label('~EN', X2 + BLADE + GAP, (sw['left'][1] + sw['right'][1]) / 2)

    # capacitor straight under the current source, in the middle between the row and the GND level (rules.md 26).
    # Its wires are 15.3 pt and not 13.5 pt, because the switch beside it is longer and both share one GND level.
    top = (X1, round(YR + (yg - YR - LEN) / 2, 4))
    cap = f.place('C', 'Capacitor', 'left', top, rot=90)
    f.wire((X1, YR), cap['left'])
    f.wire(cap['right'], (X1, yg))
    f.place('G1', 'GND', 'pin', (X1, yg))
    f.label('C_RAMP', X1 - PLATE - GAP, (cap['left'][1] + cap['right'][1]) / 2, 'right')

    # comparator: the held input on +, the ramp on -
    c = f.place('CMP', 'Comp Signs', 'in-', (XC, YR))
    f.wire((X1, YR), (X2, YR))
    f.wire((X2, YR), c['in-'])
    f.dot((X1, YR))
    f.dot((X2, YR))
    f.above('V_RAMP', X1 + 19.0, YR)                                # clear of the current source on its left and of the dot on its right
    end = (XC - STUB, c['in+'][1])
    f.wire(c['in+'], end)
    vin = f.terminal('TI', end, (-1, 0), 'V_IN').label              # the box of the label V_IN

    # counter: a block (rules.md 30) sized across by its name, with CLK under it and EN over it
    o = c['out']
    x0, w, h = round(o[0] + 30.0, 4), round(box('Counter')[1] + 16.0, 4), 22.0
    f.block('CNT', 'Counter', x0, o[1] - h, w, 2 * h)
    f.wire(o, (x0, o[1]))
    out = (round(x0 + w + STUB, 4), o[1])
    f.wire((x0 + w, o[1]), out)
    dout = f.terminal('TO', out, (1, 0), 'D_OUT').label             # the box of the label D_OUT
    xm = round(x0 + w / 2, 4)
    clk = (xm, round(o[1] + h + STUB, 4))
    f.wire((xm, o[1] + h), clk)
    f.terminal('TK', clk, (0, 1), 'CLK', side=1)
    en = (xm, round(o[1] - h - STUB, 4))
    f.wire((xm, o[1] - h), en)
    f.terminal('TE', en, (0, -1), 'EN', side=1)

    return done(f, name, dict(
        ref=[vdd, cap['left']],                                      # the reference current into the capacitor
        rst=[vdd, (X1, YR), (X2, YR), (X2, yg)],                     # the reference current through the closed switch
        cmp=[((o[0] + x0) / 2, o[1])],                               # the middle of the comparator output wire, for its logic level
        out=[(dout[1], o[1])],                                       # the right edge of the D_OUT label, for the count
        cnt=[(x0, o[1] - h), (x0 + w, o[1] + h)],                    # two corners of the block Counter, where the zoom-in figure starts
        tag=[(vin[0] - 1.5, vin[2] - 1.5), (vin[1] + 1.5, vin[3] + 1.5)]))   # two corners of a box around the label V_IN, which the page shows in the colour of the input


def counter(name):
    """The inside of the block Counter: a clock gate and a ripple counter of four flip-flops."""
    f = Figure(name, title='Single-Slope Converter, Counter', out=HERE)
    xa, yq = 0.0, 0.0                                               # input leads of the gate, row of the d and q pins
    yk = round(yq + FF['clk'][1] - FF['d'][1], 4)                   # row of the clk and qb pins
    up = 9.0                                                        # from a q pin to the wire that rises to its terminal
    b = box('D_0')
    over = up + RING_OUT + GAP + b[1] + GAP + HALF                  # from a qb pin to the wire that returns to d, clear of the label D_k
    pitch = 114.5                                                   # from one flip-flop to the next

    # clock gate, with the gated clock straight into the first flip-flop. The palette draws the AND with its
    # output on the left, so it is flipped.
    gate = pins(dict(type='AND', flip=True))
    g = f.place('AND', 'AND', 'out', (xa + gate['out'][0] - gate['in1'][0], yk), flip=True)
    xt = xa - 24.0                                                  # the three input terminals stand in one column
    f.wire((xt, g['in1'][1]), g['in1'])
    f.terminal('TC', (xt, g['in1'][1]), (-1, 0), 'CMP')
    f.wire((xt, g['in2'][1]), g['in2'])
    f.terminal('TK', (xt, g['in2'][1]), (-1, 0), 'CLK')
    xq = round(g['out'][0] + 22.0, 4)
    f.wire(g['out'], (xq, yk))

    # ripple counter: four flip-flops that each change at a rising edge of their clock
    ffs = [f.place('FF%d' % k, 'DFF QB', 'd', (round(xq + k * pitch, 4), yq)) for k in range(4)]
    yc = yq - STUB - (NODE['bottom'][1] - NODE['centre'][1])        # centre of the rings D_k, whose wires arrive from below
    yo = round(yc + b[2] - GAP - HALF, 4)                           # the returning wire runs 3 pt above the labels D_k
    yb = round(ffs[0]['r'][1] + 20.0, 4)                            # reset wire under the row: 20 pt, so that the bar of its label clears the label CLK
    for k, p in enumerate(ffs):
        xu = round(p['q'][0] + up, 4)
        f.path(p['q'], (xu, yq), (xu, yq - STUB))
        f.terminal('T%d' % k, (xu, yq - STUB), (0, -1), 'D_%d' % k, side=1)
        xj, xl = round(p['qb'][0] + over, 4), round(p['d'][0] - 10.0, 4)
        f.path(p['qb'], (xj, yk), (xj, yo), (xl, yo), (xl, yq), p['d'])
        if k < 3:
            f.wire((xj, yk), ffs[k + 1]['clk'])                     # qb is also the clock of the next flip-flop
            f.dot((xj, yk))
            f.dot((p['r'][0], yb))
        f.wire(p['r'], (p['r'][0], yb))
    f.wire((xt, yb), (ffs[3]['r'][0], yb))
    f.terminal('TR', (xt, yb), (-1, 0), '~EN')

    body = (7.56, 2.25, 51.57, 43.49)                               # outline of the DFF QB inside its frame: left, top, right, bottom. The palette has no pin on it, so it is read from the symbol SVG
    frames = [(p['d'][0] - FF['d'][0], p['d'][1] - FF['d'][1]) for p in ffs]   # left and top of each flip-flop frame
    return dict(done(f, name, dict(
        cmp=[((xt + g['in1'][0]) / 2, g['in1'][1])],                 # the middle of the wire from CMP, for its logic level
        ff=[(x + body[i], y + body[j]) for x, y in frames for i, j in ((0, 1), (2, 3))],   # two corners of each flip-flop outline
        sum=[(p['r'][0], yb) for p in ffs])), name=name)             # under each flip-flop on the reset wire, for its weight


states = dict(single_slope_count=build('single_slope_count', 'Single-Slope Converter, Counting', closed=False),
              single_slope_reset=build('single_slope_reset', 'Single-Slope Converter, Reset', closed=True))
zoom = counter('single_slope_counter')
with open(os.path.join(HERE, 'single_slope.marks.js'), 'w', encoding='utf8') as fh:
    fh.write('/* Written by single_slope.py, in pt. CIR: for each state of the circuit, the viewBox of its SVG and the\n'
             '   points that single_slope.html draws on. ZOOM: the same for the inside of the block Counter. */\n'
             'const CIR = {\n' + ',\n'.join(' %s: %s' % (json.dumps(k), json.dumps(v)) for k, v in states.items()) + '\n};\n'
             'const ZOOM = %s;\n' % json.dumps(zoom))
