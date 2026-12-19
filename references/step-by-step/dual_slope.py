"""Dual-slope converter in its three states, for the step-by-step page dual_slope.html beside this script.

It is the single-slope converter of single_slope.py with two changes: a switch P2 stands between the reference
current and the capacitor, and the reset switch has become the input branch, a switch P1 over the input current.

Netlist
  I_REF   VDD -> a             the reference current, as in the single-slope converter
  SW2     a -> int             closed while P2 is high, the counting phase, so it carries P2 (rules.md 33)
  C_INT   int -> gnd
  SW1     int -> b             closed while P1 is high, a fixed number of clocks, so it carries P1
  I_IN    b -> gnd             the input current, which draws charge out of the capacitor
  CMP     + on terminal V_REF, - on int, output cmp, high while V_INT is below V_REF
  CNT     cmp -> terminal D_OUT, clocked from terminal CLK, enabled from terminal P2
          It counts the clock while P2 and cmp are high.

States
  dual_slope_idle    SW1 and SW2 open, before P1 and after the count
  dual_slope_input   SW1 closed, for the time in which the input current discharges C_INT
  dual_slope_count   SW2 closed, for the time in which the reference current charges C_INT

One function builds the three states from the same coordinates, so nothing moves when the page swaps one picture
for another. The Switch Closed has the frame and the pins of the Switch.

A branch rests while its switch is open, and the page shows it in grey. The mark rest of a state holds one box
around each branch that rests in it, as two corners. A box ends on the edge of the junction dot of its branch,
so the dot and the row stay outside.

Run from the repository root: python3 references/step-by-step/dual_slope.py
It writes the three SVGs beside this script, and dual_slope.marks.js with the points that the page draws on.
This script is the master of the three pictures, so it does not keep their layout JSON.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', 'tools')))
from layout import DOT_OUT, Figure, GAP, STUB, box, reach           # noqa: E402
from render import pins                                             # noqa: E402

X1, YR = 70.0, 160.0                                                # column of the reference branch and the capacitor, row of the node int
X2, XC = X1 + 84.0, X1 + 136.0                                      # column of the input branch, input leads of the comparator
# sizes from the palette: the pins of a symbol in its frame, and how far a drawing reaches from a pin
CAP, SRC = pins(dict(type='Capacitor')), pins(dict(type='Current Source'))
LEN = CAP['right'][0] - CAP['left'][0]                              # the capacitor from pin to pin
SOURCE, PLATE = SRC['top'][0], CAP['left'][1]                       # from the axis of a current source and of a capacitor to the side of its frame
BLADE = reach('Switch', 'left', rot=90)['right']                    # the open blade of a standing switch reaches this far to the right of the contacts


def mid(p, a, b):
    """The height halfway between two pins of a standing symbol."""
    return (p[a][1] + p[b][1]) / 2


def done(f, name, marks):
    """Render the figure. Returns its viewBox and the points that the page draws on."""
    f.finish()
    os.remove(os.path.join(HERE, name + '.json'))
    svg = open(os.path.join(HERE, name + '.svg'), encoding='utf8').read()
    return dict(viewBox=[float(v) for v in svg.split('viewBox="')[1].split('"')[0].split()],
                marks={k: [[round(x, 3), round(y, 3)] for x, y in v] for k, v in marks.items()})


def build(name, title, p1, p2):
    """One state of the converter."""
    f = Figure(name, title=title, out=HERE)

    # reference branch above the row: VDD, the reference current, and the switch P2 into the node
    s2 = f.place('S2', 'Switch Closed' if p2 else 'Switch', 'right', (X1, YR - STUB), rot=90)
    f.wire(s2['right'], (X1, YR))
    src = f.place('IR', 'Current Source', 'bottom', (X1, round(s2['left'][1] - STUB, 4)))
    f.wire(src['bottom'], s2['left'])
    vdd = (X1, round(src['top'][1] - STUB, 4))                     # the source has no lead, so a 13.5 pt wire brings VDD in from above
    f.wire(src['top'], vdd)
    f.vdd('VD', vdd)
    f.label('I_REF', X1 - SOURCE - GAP, mid(src, 'top', 'bottom'), 'right')
    n2 = f.label('P2', X1 + BLADE + GAP, mid(s2, 'left', 'right'))  # the box of the name P2

    # input branch below the row: the switch P1, and the input current to GND
    s1 = f.place('S1', 'Switch Closed' if p1 else 'Switch', 'left', (X2, YR + STUB), rot=90)
    f.wire((X2, YR), s1['left'])
    sin = f.place('II', 'Current Source', 'top', (X2, round(s1['right'][1] + STUB, 4)))
    f.wire(s1['right'], sin['top'])
    yg = round(sin['bottom'][1] + STUB, 4)                          # GND level of both branches
    f.wire(sin['bottom'], (X2, yg))
    f.place('G2', 'GND', 'pin', (X2, yg))
    n1 = f.label('P1', X2 + BLADE + GAP, mid(s1, 'left', 'right'))  # the boxes of the names P1 and I_IN
    nin = f.label('I_IN', X2 - SOURCE - GAP, mid(sin, 'top', 'bottom'), 'right')

    # capacitor straight under the reference branch, in the middle between the row and the GND level (rules.md 26)
    top = (X1, round(YR + (yg - YR - LEN) / 2, 4))
    cap = f.place('C', 'Capacitor', 'left', top, rot=90)
    f.wire((X1, YR), cap['left'])
    f.wire(cap['right'], (X1, yg))
    f.place('G1', 'GND', 'pin', (X1, yg))
    f.label('C_INT', X1 - PLATE - GAP, mid(cap, 'left', 'right'), 'right')

    # comparator: the reference on +, the capacitor voltage on -
    c = f.place('CMP', 'Comp Signs', 'in-', (XC, YR))
    f.wire((X1, YR), (X2, YR))
    f.wire((X2, YR), c['in-'])
    f.dot((X1, YR))
    f.dot((X2, YR))
    f.above('V_INT', X1 + 44.0, YR)                                 # clear of the label P2 on its left and of the label V_REF on its right
    end = (XC - STUB, c['in+'][1])
    f.wire(c['in+'], end)
    f.terminal('TR', end, (-1, 0), 'V_REF')

    # counter: a block (rules.md 30) sized across by its name, with CLK under it and its enable P2 over it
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
    f.terminal('TE', en, (0, -1), 'P2', side=1)

    # a box around each branch with its names, from the edge of its junction dot outward
    reference = [(0.0, 0.0), (n2[1] + 2.0, YR - DOT_OUT)]
    inp = [(nin[0] - 2.0, YR + DOT_OUT), (n1[1] + 2.0, yg + 20.0)]
    return done(f, name, dict(
        ref=[vdd, cap['left']],                                      # the reference current into the capacitor
        inp=[cap['left'], (X1, YR), (X2, YR), (X2, yg)],             # the input current out of the capacitor to GND
        cmp=[((o[0] + x0) / 2, o[1])],                               # the middle of the comparator output wire, for its logic level
        out=[(dout[1], o[1])],                                       # the right edge of the D_OUT label, for the count
        rest=([] if p2 else reference) + ([] if p1 else inp),        # the branches that rest in this state
        tag=[(nin[0] - 1.5, nin[2] - 1.5), (nin[1] + 1.5, nin[3] + 1.5)]))   # two corners of a box around the label I_IN, which the page shows in the colour of the input while P1 is high


states = dict(dual_slope_idle=build('dual_slope_idle', 'Dual-Slope Converter, Idle', p1=False, p2=False),
              dual_slope_input=build('dual_slope_input', 'Dual-Slope Converter, Input', p1=True, p2=False),
              dual_slope_count=build('dual_slope_count', 'Dual-Slope Converter, Counting', p1=False, p2=True))
with open(os.path.join(HERE, 'dual_slope.marks.js'), 'w', encoding='utf8') as fh:
    fh.write('/* Written by dual_slope.py, in pt. CIR: for each state of the circuit, the viewBox of its SVG and the\n'
             '   points that dual_slope.html draws on. rest holds two corners for each box around a part that rests. */\n'
             'const CIR = {\n' + ',\n'.join(' %s: %s' % (json.dumps(k), json.dumps(v)) for k, v in states.items()) + '\n};\n')
