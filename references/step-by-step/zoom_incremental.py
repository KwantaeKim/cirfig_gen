"""Zoom-incremental converter in its three states, for the step-by-step page zoom_incremental.html beside this
script. It is the input node of a light-to-digital converter with a current-domain zoom, reduced to a single-ended
circuit with a first-order loop.

Netlist
  PD      terminal V_BIAS -> in     the photodiode, whose current I_PD flows into the node in
  A       + on terminal V_REF, - on in, output vo, which carries the name V_O1
  R_F     in -> vo                  the feedback of the static zoom: the amplifier is a resistive TIA
  SW      in -> vo                  reset switch, closed while RST is high, so it carries RST (rules.md 33)
  C_INT   in -> vo                  the feedback of the fine conversion: the amplifier is an integrator
  CMP     + on terminal V_REF, - on vo, output cmp, high while V_O1 is below V_REF
  SAR     cmp -> code D_ZOOM        the logic of the successive-approximation search, a block (rules.md 30)
  DAC8    code D_ZOOM -> in         the zoom DAC, which draws I_DAC out of the node
  DAC1    cmp -> in                 the 1-bit feedback DAC, which draws I_FB out of the node. Its input wire
                                    carries the name D_OUT
Both DACs are flipped: the flat, digital side faces right, and the tip faces the input node on the left
(rules.md 29). The zoom path is the inner loop and the feedback path runs around it, so no wire crosses.

States
  zoom_incremental_search    the static zoom: SW open, and R_F carries I_F, which is I_PD minus I_DAC
  zoom_incremental_reset     the first clock of the fine conversion: SW closed
  zoom_incremental_convert   the fine conversion: SW open, and C_INT takes I_INT, which is I_F minus I_FB

One function builds the three states from the same coordinates, so nothing moves when the page swaps one picture
for another. The Switch Closed has the frame and the pins of the Switch.

Every current that the page plots has a Current Arrow with its name (rules.md 28), in the direction in which the
current counts as positive. An arrow and its name have the colour of their trace in the states in which the
current flows, and they are black in the other states, where a box of the mark rest holds them.

The mark rest of a state holds one box around each part that rests in it, as two corners. The page shows what
lies in a box in grey. The boxes of a state do not overlap, and a box ends on the edge of a junction dot, so the
dot and the working wires stay outside.
  search    the feedback rows of the reset switch and of C_INT with the wires that feed them, and the feedback
            DAC with its column, its input wire and the arrow I_FB
  reset     the feedback row of R_F with the arrow I_F, and the SAR logic with the wire into it
  convert   the same, and the feedback row of the reset switch

Run from the repository root: python3 references/step-by-step/zoom_incremental.py
It writes the three SVGs beside this script, and zoom_incremental.marks.js with the points that the page draws on.
This script is the master of the three pictures, so it does not keep their layout JSON.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..', 'tools')))
from layout import DOT_OUT, Figure, GAP, STUB, box, reach, write_marks   # noqa: E402
from render import Fig, palette_table, pins, place_symbol           # noqa: E402

XP, Y0 = 70.0, 100.0                                                # column of the photodiode, input row
XB, XN, XA = XP + 40.0, XP + 80.0, XP + 120.0                       # column of the zoom DAC, input column of the feedback rows, input leads of the amplifier
XO, XC = XA + 92.0, XA + 168.0                                      # output column of the feedback rows, input leads of the comparator
XM = (XN + XO) / 2                                                  # the middle of the feedback rows
YF, YS, YC = Y0 + 42.0, Y0 + 92.0, Y0 + 134.0                       # feedback rows of R_F, of the reset switch and of C_INT
Y1, Y2 = Y0 + 190.0, Y0 + 252.0                                     # rows of the zoom DAC with the SAR logic, and of the feedback DAC
SIG, FIX, BAD = '#1764c4', '#0b8a5f', '#d92d20'                     # the colours that the page gives the input, the currents of the DACs and what is left


def drawing(kind):
    """The drawing of a symbol without pins in its own frame, as (x0, x1, y0, y1)."""
    fig = Fig()
    place_symbol(fig, dict(id='x', type=kind, left=0.0, top=0.0, flip=False), palette_table())
    xs, ys = [p[0] for p in fig.pts], [p[1] for p in fig.pts]
    return min(xs), max(xs), min(ys), max(ys)


# sizes from the palette: the pins of a symbol in its frame, and how far a drawing reaches from a pin
AMP = pins(dict(type='Amp'))
YOUT = round(Y0 - (AMP['in-'][1] - AMP['out'][1]), 4)               # output row of the amplifier
LIGHT, ARROW = drawing('Light'), drawing('Current Arrow')
LONG = ARROW[3] - ARROW[2]                                          # a Current Arrow from its end to its tip
DAC = reach('DAC', 'analog', flip=True)                             # the body of a flipped DAC around its tip
DIODE, SWITCH = reach('Diode', 'anode'), reach('Switch', 'left')


def lying(f, sid, kind, y):
    """A device lying on the feedback row y, centred between the two columns. Returns its pins."""
    p = pins(dict(type=kind))
    return f.place(sid, kind, 'left', (round(XM - (p['right'][0] - p['left'][0]) / 2, 4), y))


def under(f, text, kind, y):
    """The name of a device lying on the row y, 3 pt under its body and centred on it across. Returns its box."""
    b = box(text)
    return f.label(text, XM - (b[1] - b[0]) / 2, y + reach(kind, 'left')['down'] + GAP - b[2])


def dac(f, sid, column, y):
    """A flipped DAC on the row y, its tip 13.5 pt right of a column that hangs on the input row. Returns its pins."""
    tip = (column + STUB, y)
    d = f.place(sid, 'DAC', 'analog', tip, flip=True)
    f.label('IDAC', tip[0] + 17.5, y)                               # named for the current that it draws. Its left edge 17.5 pt from the tip (AGENTS.md, Common pins)
    f.path((column, Y0), (column, y), tip)
    f.dot((column, Y0))
    return d


def frame(b, pad=1.0):
    """Two corners around a box (x0, x1, y0, y1) that a label helper or arrow() returned."""
    return [(b[0] - pad, b[2] - pad), (b[1] + pad, b[3] + pad)]


def build(name, title, phase):
    """One state of the converter. phase is 'search', 'reset' or 'convert'."""
    f = Figure(name, title=title, out=HERE)
    fine = phase != 'search'

    # photodiode above the input row, with the light on it: its current flows into the node
    pd = f.place('PD', 'Diode', 'anode', (XP, Y0))
    top = (XP, round(pd['cathode'][1] - STUB, 4))
    f.wire(pd['cathode'], top)
    f.terminal('TB', top, (0, -1), 'V_BIAS', side=1)
    tip = (XP - 11.5, Y0 - 17.0)                                    # the ray ends 5 pt from the slanted edge of the diode
    f.symbols.append(dict(id='LT', type='Light', left=round(tip[0] - LIGHT[1], 4), top=round(tip[1] - LIGHT[2], 4), flip=False))

    # amplifier: the input node on -, the reference on +
    a = f.place('A', 'Amp', 'in-', (XA, Y0))
    f.wire((XP, Y0), a['in-'])
    end = (round(a['in+'][0] - STUB, 4), a['in+'][1])
    f.wire(a['in+'], end)
    f.terminal('TR', end, (-1, 0), 'V_REF')
    f.wire(a['out'], (XO, YOUT))

    # three feedback rows under the amplifier: R_F, then the reset switch, then the capacitor
    res = lying(f, 'RF', 'Resistor', YF)
    sw = lying(f, 'SW', 'Switch Closed' if phase == 'reset' else 'Switch', YS)
    cap = lying(f, 'C', 'Capacitor', YC)
    ro = res['right'][1]                                            # the height at which the resistor reaches the output column
    f.path((XN, Y0), (XN, YF), (XN, YS), (XN, YC), cap['left'])
    f.wire((XN, YF), res['left'])
    f.wire((XN, YS), sw['left'])
    f.path(cap['right'], (XO, YC), (XO, YS), (XO, ro), (XO, YOUT))
    f.wire(res['right'], (XO, ro))
    f.wire(sw['right'], (XO, YS))
    for p in ((XN, Y0), (XN, YF), (XN, YS), (XO, YS), (XO, ro), (XO, YOUT)):
        f.dot(p)
    nrf = under(f, 'R_F', 'Resistor', YF)
    # the name R_F stands over the switch, so its own name goes under it (rules.md 33)
    nsw = under(f, 'RST', 'Switch', YS)
    ncap = under(f, 'C_INT', 'Capacitor', YC)

    # comparator: the reference on +, the integrator output on -
    c = f.place('CMP', 'Comp Signs', 'in-', (XC, YOUT))
    f.wire((XO, YOUT), c['in-'])
    end = (XC - STUB, c['in+'][1])
    f.wire(c['in+'], end)
    f.terminal('TC', end, (-1, 0), 'V_REF')
    f.below('V_O1', XO + 7.0, YOUT)                                 # the label V_REF stands over this wire, so the name of the node goes under it (rules.md 31)
    o = c['out']

    # the zoom path, the inner loop: the comparator output comes down to the SAR logic, whose code sets the zoom DAC
    turn = round(o[0] + 20.0, 4)
    w, h = round(box('SAR Logic')[1] + 16.0, 4), 44.0
    x1 = round(turn - STUB, 4)
    x0 = round(x1 - w, 4)
    f.block('SAR', 'SAR Logic', x0, Y1 - h / 2, w, h)
    f.path(o, (turn, o[1]), (turn, Y1), (x1, Y1))
    d8 = dac(f, 'DAC8', XB, Y1)
    f.wire(d8['digital'], (x0, Y1))
    code = f.above('D_ZOOM', d8['digital'][0] + 10.0, Y1)           # the code on the wire into the DAC
    ycode = f.labels[-1]['y']

    # the feedback path, the outer loop: the bit comes down past the SAR logic and back along the lowest row
    d1 = dac(f, 'DAC1', XP, Y2)
    f.path((turn, Y1), (turn, Y2), d1['digital'])
    f.dot((turn, Y1))
    bit = f.above('D_OUT', d1['digital'][0] + 10.0, Y2)             # the bit on the wire into the DAC
    ybit = f.labels[-1]['y']

    # the currents. The leads of the photodiode are too short for an arrow, so the arrow of I_PD stands beside its
    # body. The arrows of the DAC currents end 3 pt over the DAC bodies, clear of the feedback rows
    def beside(y):
        return y - DAC['up'] - GAP - LONG / 2                       # the middle of an arrow whose tip ends 3 pt over the DAC on the row y
    f.arrow('APD', (XP, (pd['cathode'][1] + Y0) / 2), (0, 1), text='I_PD', edge=DIODE['right'], colour=SIG)
    f.arrow('ADAC', (XB, beside(Y1)), (0, 1), text='I_DAC', colour=FIX)
    af = f.arrow('AF', ((XN + res['left'][0]) / 2, YF), (1, 0), side=-1, text='I_F', colour=None if fine else BAD)
    afb = f.arrow('AFB', (XP, beside(Y2)), (0, 1), text='I_FB', colour=FIX if fine else None)
    f.arrow('AINT', ((XN + cap['left'][0]) / 2, YC), (1, 0), side=-1, text='I_INT', colour=BAD if fine else None)

    # the boxes around the parts that rest
    edge = YS - SWITCH['up'] - GAP                                  # between the row of R_F with its name and the open blade of the switch
    row = Y2 - DAC['up'] - GAP / 2                                  # between the arrow I_FB and the body of the feedback DAC
    search = [(XN - 2.0, YF + DOT_OUT), (XN + 2.0, edge),           # the wire from the row of R_F down to the switch and the capacitor, on the input side
              (XO - 2.0, ro + DOT_OUT), (XO + 2.0, edge),           # and on the output side
              (XN - DOT_OUT - 0.5, edge), (XO + DOT_OUT + 0.5, YC + 2.0),   # the rows of the switch and the capacitor, with their two dots and the arrow I_INT
              (cap['left'][0] - 1.0, YC + 2.0), (cap['right'][0] + 1.0, ncap[3] + 1.0),   # the lower half of the capacitor and its name
              (XP - 2.0, Y0 + DOT_OUT), (XP + 2.0, row),            # the column of the feedback DAC
              (turn - 2.0, Y1 + DOT_OUT), (turn + 2.0, row),        # the wire that brings the bit down past the SAR logic
              (XP - 2.0, row), (turn + 2.0, Y2 + DAC['down'] + 2.0)] + frame(afb)   # the feedback DAC with its input wire, and the arrow I_FB
    top_f = YF - reach('Resistor', 'left')['up'] - 1.5              # just over the body of R_F
    off = [(af[0] - 1.0, af[2] - 1.0), (af[1] + 1.0, top_f),        # the arrow I_F with its name, down to the row of R_F
           (XN + DOT_OUT, top_f), (XO - DOT_OUT, nrf[3] + 1.0),     # the row of R_F with its name
           (x0 - 2.0, Y1 - h / 2 - 2.0), (turn - DOT_OUT, Y1 + h / 2 + 2.0)]   # the SAR logic and the wire from the comparator output into it
    low = YS + SWITCH['down'] + GAP / 2                             # between the contacts of the switch and its name
    open_sw = [(XN + DOT_OUT, edge), (XO - DOT_OUT, low)] + [(nsw[0] - 1.0, low), (nsw[1] + 1.0, nsw[3] + 1.0)]   # the open switch, and its name

    return f.picture(
        pd=[top, (XP, Y0)],                                          # the photocurrent into the node
        zd=[(XP, Y0), (XB, Y0), (XB, Y1), d8['analog']],             # the zoom DAC current out of the node
        fd=[(XP, Y0), (XP, Y2), d1['analog']],                       # the feedback DAC current out of the node
        res=[(XP, Y0), (XN, Y0), (XN, YF), (XO, ro), (XO, YOUT)],    # what is left, through R_F
        rst=[(XP, Y0), (XN, Y0), (XN, YS), (XO, YS), (XO, YOUT)],    # through the closed reset switch
        int=[(XP, Y0), (XN, Y0), (XN, YC), (XO, YC), (XO, YOUT)],    # into the capacitor
        lvl=[((o[0] + turn) / 2, o[1])],                             # the middle of the comparator output wire, for its logic level
        code=[(code[1], ycode)],                                     # the right end of the label D_ZOOM, for the code
        bit=[(bit[1], ybit)],                                        # the right end of the label D_OUT, for the bit
        rest=search if phase == 'search' else off + (open_sw if phase == 'convert' else []))


states = dict(zoom_incremental_search=build('zoom_incremental_search', 'Zoom-Incremental Converter, Static Zoom', 'search'),
              zoom_incremental_reset=build('zoom_incremental_reset', 'Zoom-Incremental Converter, Reset', 'reset'),
              zoom_incremental_convert=build('zoom_incremental_convert', 'Zoom-Incremental Converter, Fine Conversion', 'convert'))
write_marks(os.path.join(HERE, 'zoom_incremental.marks.js'),
            'Written by zoom_incremental.py, in pt. CIR: for each state of the circuit, the viewBox of its SVG and the\n'
            '   points that zoom_incremental.html draws on. rest holds two corners for each box around a part that rests.',
            CIR=states)
