"""Triple-slope converter in its four states, for the step-by-step page triple_slope.html beside this script.

It is the dual-slope converter of dual_slope.py with two changes. There are two reference currents, a coarse one
behind the switch P2 and a fine one behind the switch P3. The capacitor stands in a bridge of four switches between
the node int and V_REF, so that P3 turns it around. Its lower side is on V_REF, where the dual-slope converter has
GND, because the turn must mirror the capacitor voltage about V_REF.

Netlist
  I_REFC  VDD -> a             the coarse reference current
  SW2     a -> int             closed while P2 is high, the coarse count, so it carries P2 (rules.md 33)
  I_REFF  VDD -> b             the fine reference current
  SW3     b -> int             closed while P3 is high, the fine count
  SA      int -> ca            closed while P3 is low, so it carries P3 with a bar (rules.md 32)
  SB      int -> cb            closed while P3 is high
  C_INT   ca -> cb
  SC      ca -> terminal V_REF closed while P3 is high
  SD      cb -> terminal V_REF closed while P3 is low
  SW1     int -> c             closed while P1 is high, a fixed number of clocks
  I_IN    c -> gnd             the input current, which draws charge out of the capacitor
  CMP     + on terminal V_REF, - on int, output cmp, high while V_INT is below V_REF
  CNT     cmp -> terminal D_OUT, clocked from terminal CLK, with the terminals P2 and P3
          A clock edge adds the ratio of the two reference currents while P2 is high, and it takes one away
          while P3 is high.

States
  triple_slope_idle    SA and SD closed, every other switch open, before P1 and after the fine count
  triple_slope_input   SW1 closed, for the time in which the input current discharges C_INT
  triple_slope_coarse  SW2 closed, for the time in which the coarse current charges C_INT
  triple_slope_fine    SW3, SB and SC closed and SA and SD open, for the time in which the capacitor is turned
                       around and the fine current charges it

One function builds the four states from the same coordinates, so nothing moves when the page swaps one picture
for another. The Switch Closed has the frame and the pins of the Switch.

A branch and a bridge switch rest while the switch is open, and the page shows them in grey. The mark rest of a
state holds boxes around the parts that rest in it, each as two corners. A box ends on the edge of a junction dot
or of the lower rail, so the dots, the row, the capacitor and the rail stay outside.

Run from the repository root: python3 references/step-by-step/triple_slope.py
It writes the four SVGs beside this script, and triple_slope.marks.js with the points that the page draws on.
This script is the master of the four pictures, so it does not keep their layout JSON.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', 'tools')))
from layout import DOT_OUT, Figure, GAP, HALF, STUB, box, reach     # noqa: E402
from render import pins                                             # noqa: E402

# sizes from the palette: the pins of a symbol in its frame, and how far a drawing reaches from a pin
CAP, SRC = pins(dict(type='Capacitor')), pins(dict(type='Current Source'))
LEN = CAP['right'][0] - CAP['left'][0]                              # the capacitor from pin to pin
SOURCE, PLATE = SRC['top'][0], CAP['left'][1]                       # from the axis of a current source and of a capacitor to the side of its frame
BLADE = reach('Switch', 'left', rot=90)['right']                    # the open blade of a standing switch reaches this far to the right of the contacts
XL, YR = 90.0, 160.0                                                # left leg of the bridge with the coarse branch above it, row of the node int
ARM = 18.0                                                          # wire from a leg to the capacitor, long enough to keep the name C_INT 3 pt from an open blade
XR = round(XL + 2 * ARM + LEN, 4)                                   # right leg of the bridge with the fine branch above it
XA = round((XL + XR) / 2, 4)                                        # middle of the bridge
X3, XC = XR + 84.0, XR + 136.0                                      # column of the input branch, input leads of the comparator
CONTACT = 5.2                                                       # a name on the left of a leg ends this far, and the 3 pt gap, from the leg, which keeps the bar of a name 3 pt from the contact ring above it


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


def switch(f, sid, closed, top, flip=False):
    """A standing switch with its upper contact on the point top. Its blade hinges on the lower contact, or on the
    upper one when it is flipped. Returns its lower contact and its middle height."""
    s = f.place(sid, 'Switch Closed' if closed else 'Switch', 'right' if flip else 'left', top, flip=flip, rot=90)
    return s['left' if flip else 'right'], mid(s, 'left', 'right')


def build(name, title, p1, p2, p3):
    """One state of the converter."""
    f = Figure(name, title=title, out=HERE)

    # the two reference branches above the row: VDD, a reference current, and a switch into the node
    def reference(x, sid, closed, current, phase, side):
        s = f.place('S' + sid, 'Switch Closed' if closed else 'Switch', 'right', (x, YR - STUB), rot=90)
        f.wire(s['right'], (x, YR))
        src = f.place('I' + sid, 'Current Source', 'bottom', (x, round(s['left'][1] - STUB, 4)))
        f.wire(src['bottom'], s['left'])
        vdd = (x, round(src['top'][1] - STUB, 4))                  # the source has no lead, so a 13.5 pt wire brings VDD in from above
        f.wire(src['top'], vdd)
        f.vdd('V' + sid, vdd)
        ni = f.label(current, x + side * (SOURCE + GAP), mid(src, 'top', 'bottom'), 'left' if side > 0 else 'right')
        np = f.label(phase, x + BLADE + GAP, mid(s, 'left', 'right'))
        # the VDD end, the height halfway between the source and the switch, and the boxes of the two names
        return vdd, (src['bottom'][1] + s['left'][1]) / 2, ni, np
    vc, _, _, n2 = reference(XL, 'C', p2, 'I_REFC', 'P2', -1)
    vf, ys, nf, n3 = reference(XR, 'F', p3, 'I_REFF', 'P3', 1)

    # the bridge below the row: P3 turns the capacitor around between the node int and V_REF.
    # All four blades hinge on the capacitor side. The names of the left leg stand on its left, because the capacitor
    # and its name occupy the right (rules.md 33)
    def leg(x, sid, upper, lower, side):
        a, ya = switch(f, sid + 'U', upper[1], (x, YR + STUB))
        f.wire((x, YR), (x, YR + STUB))
        yj = round(a[1] + STUB, 4)                                 # height of the capacitor
        f.wire(a, (x, yj))
        b, yb = switch(f, sid + 'L', lower[1], (x, round(yj + STUB, 4)), flip=True)
        f.wire((x, yj), (x, round(yj + STUB, 4)))
        yv = round(b[1] + STUB, 4)                                 # height of the lower rail
        f.wire(b, (x, yv))
        names = [f.label(text, x + (BLADE + GAP if side > 0 else -CONTACT - GAP), y, 'left' if side > 0 else 'right')
                 for text, y in ((upper[0], ya), (lower[0], yb))]
        f.dot((x, yj))
        return yj, yv, names                                       # the two heights, and the boxes of the two names
    yj, yv, (na, nc) = leg(XL, 'A', ('~P3', not p3), ('P3', p3), -1)
    _, _, (nb, nd) = leg(XR, 'B', ('P3', p3), ('~P3', not p3), 1)
    cap = f.place('C', 'Capacitor', 'left', (XL + ARM, yj))
    f.wire((XL, yj), cap['left'])
    f.wire(cap['right'], (XR, yj))
    f.centred('C_INT', XA, yj - PLATE - GAP - box('C_INT')[3])     # over the capacitor
    f.wire((XL, yv), (XR, yv))
    yt = round(yv + STUB, 4)
    f.wire((XA, yv), (XA, yt))
    f.dot((XA, yv))
    f.terminal('TV', (XA, yt), (0, 1), 'V_REF')

    # input branch below the row: the switch P1, and the input current to GND
    b, y1 = switch(f, 'S1', p1, (X3, YR + STUB))
    f.wire((X3, YR), (X3, YR + STUB))
    sin = f.place('II', 'Current Source', 'top', (X3, round(b[1] + STUB, 4)))
    f.wire(b, sin['top'])
    yg = round(sin['bottom'][1] + STUB, 4)
    f.wire(sin['bottom'], (X3, yg))
    f.place('G', 'GND', 'pin', (X3, yg))
    n1 = f.label('P1', X3 + BLADE + GAP, y1)
    nin = f.label('I_IN', X3 + SOURCE + GAP, mid(sin, 'top', 'bottom'))   # on the right, clear of the switch names beside the right leg

    # comparator: the reference on +, the capacitor voltage on -
    c = f.place('CMP', 'Comp Signs', 'in-', (XC, YR))
    f.wire((XL, YR), (XR, YR))
    f.wire((XR, YR), (X3, YR))
    f.wire((X3, YR), c['in-'])
    for x in (XL, XR, X3):
        f.dot((x, YR))
    f.above('V_INT', XR + 44.0, YR)                                 # clear of the label P3 on its left and of the label V_REF on its right
    end = (XC - STUB, c['in+'][1])
    f.wire(c['in+'], end)
    f.terminal('TR', end, (-1, 0), 'V_REF')

    # counter: a block (rules.md 30) sized across by its name, with CLK under it and the two phases P2 and P3 over it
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
    for sid, x, text, side in (('T2', round(x0 + w / 4, 4), 'P2', -1), ('T3', round(x0 + 3 * w / 4, 4), 'P3', 1)):
        en = (x, round(o[1] - h - STUB, 4))
        f.wire((x, o[1] - h), en)
        f.terminal(sid, en, (0, -1), text, side=side)

    # A box around each branch with its names, from the edge of its junction dot outward. The fine branch takes two
    # boxes, a wide one for the source with its name and a narrower one for the switch, which keeps clear of the
    # label V_INT
    coarse = [(0.0, 0.0), (n2[1] + 2.0, YR - DOT_OUT)]
    fine = [(XR - SOURCE - 2.0, 0.0), (nf[1] + 2.0, ys), (XR - SOURCE - 2.0, ys), (n3[1] + 2.0, YR - DOT_OUT)]
    inp = [(X3 - SOURCE - 2.0, YR + DOT_OUT), (n1[1] + 2.0, yg + 20.0)]

    def around(x, y0, y1, label):
        """A box around a bridge switch with its two wires, between the heights y0 and y1, and with its name, whose
        box is label."""
        return [(min(label[0] - 3.0, x - CONTACT - 1.0), y0), (max(label[1] + 3.0, x + BLADE + 1.0), y1)]
    high = around(XR, YR + DOT_OUT, yj - DOT_OUT, nb) + around(XL, yj + DOT_OUT, yv - HALF, nc)   # SB and SC, which close while P3 is high
    low = around(XL, YR + DOT_OUT, yj - DOT_OUT, na) + around(XR, yj + DOT_OUT, yv - HALF, nd)    # SA and SD, which close while P3 is low
    return done(f, name, dict(
        crs=[vc, (XL, yj), (XR, yj), (XR, yv), (XA, yv), (XA, yt)],                           # the coarse current through the capacitor to V_REF
        fin=[vf, (XR, yj), (XL, yj), (XL, yv), (XA, yv), (XA, yt)],                           # the fine current through the turned capacitor to V_REF
        inp=[(XA, yt), (XA, yv), (XR, yv), (XR, yj), (XL, yj), (XL, YR), (X3, YR), (X3, yg)],   # the input current out of the capacitor to GND
        cmp=[((o[0] + x0) / 2, o[1])],                                                        # the middle of the comparator output wire, for its logic level
        out=[(dout[1], o[1])],                                                                # the right edge of the D_OUT label, for the count
        rest=([] if p1 else inp) + ([] if p2 else coarse) + (low if p3 else fine + high),     # the branches and the bridge switches that rest in this state
        tag=[(nin[0] - 1.5, nin[2] - 1.5), (nin[1] + 1.5, nin[3] + 1.5)]))                    # two corners of a box around the label I_IN, which the page shows in the colour of the input while P1 is high


states = dict(triple_slope_idle=build('triple_slope_idle', 'Triple-Slope Converter, Idle', p1=False, p2=False, p3=False),
              triple_slope_input=build('triple_slope_input', 'Triple-Slope Converter, Input', p1=True, p2=False, p3=False),
              triple_slope_coarse=build('triple_slope_coarse', 'Triple-Slope Converter, Coarse Count', p1=False, p2=True, p3=False),
              triple_slope_fine=build('triple_slope_fine', 'Triple-Slope Converter, Fine Count', p1=False, p2=False, p3=True))
with open(os.path.join(HERE, 'triple_slope.marks.js'), 'w', encoding='utf8') as fh:
    fh.write('/* Written by triple_slope.py, in pt. CIR: for each state of the circuit, the viewBox of its SVG and the\n'
             '   points that triple_slope.html draws on. rest holds two corners for each box around a part that rests. */\n'
             'const CIR = {\n' + ',\n'.join(' %s: %s' % (json.dumps(k), json.dumps(v)) for k, v in states.items()) + '\n};\n')
