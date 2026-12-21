# Instructions for coding agents

This repository draws analog circuit schematics as single SVG files for slides.
When the user asks for a circuit, follow this workflow.

## Workflow

0. First time only: if `tools/glyphs.json` does not exist, build it from the fonts installed
   on this computer with `python3 tools/make_glyphs.py`. It needs fontTools: if it is missing,
   ask the user before running `pip install fonttools`. Tell the user which font was chosen.
   If it is not Arial Narrow or Liberation Sans Narrow, suggest installing Liberation Sans
   Narrow (free) and running the script again.
1. Read `rules.md`. Every rule there is mandatory.
2. Pick symbols from `palette/palette.csv`. Use each at exactly its `width_pt` × `height_pt`.
3. Work out every pin from the symbol SVG in `palette/`:
   pin = (left + x × scale, top + y × scale), where (x, y) is the end of the lead in the SVG
   and scale = `width_pt` / SVG viewBox width. For a flipped symbol, the x offset becomes
   `width_pt` − x × scale. The pins of the most common symbols are listed below.
4. Write the layout to `output/<name>.json` (format below). Compute the coordinates in a
   short Python script instead of typing them: place each symbol by the point its lead must
   reach, derive every pin from the offsets below, and let the wires follow from the pins.
   `tools/layout.py` has the helpers for this. Its `Figure` places a symbol by one of its
   named pins and returns all its pins, adds wires, dots, terminals, supplies, labels,
   blocks and current arrows, and `finish()` writes the JSON and renders it. `arrow()` places
   a Current Arrow beside a wire or a device body with the name of its current (rule 28) and
   returns the box around both. Each label helper returns the box
   of the label it placed, and `terminal()` returns the centre of its ring with that box as
   its attribute `label`. Take the edge of a placed label from there and do not rebuild it
   from the text width. The docstring at its top shows a script.
   Keep the script as `output/build/<name>.py` and make later edits there, then rerun it.
5. Render and check it, running from the repository root:
   `python3 tools/render.py "output/<name>.json"`
   It writes `output/<name>.svg`, prints the size in pt, and lists any wire end that misses a
   pin or wire. Fix every reported problem and render again.
6. Make a PNG preview and look at it. On macOS:
   `qlmanage -t -s 1200 -o output "output/<name>.svg"`, then rename the result from
   `<name>.svg.png` to `<name>.png`. `qlmanage` draws a square thumbnail and crops a figure
   that is wider than tall, so preview a wide figure from a temporary copy whose viewBox is
   padded to a square. `rsvg-convert -z 2.5 -b white` has neither problem if it is installed.
   Make a second, cropped preview of any dense area: a 3 pt gap is invisible at full view.
   Then go through the checklist under Quality control below.
7. Report to the user: the SVG path, its exact size in pt, the topology (which transistor does
   what, input polarity), and the check results, including every wire crossing and every
   place where a rule could not be met. Tell them to insert it at 100% and never resize it.
   A 16:9 slide is 960 × 540 pt. If the figure is wider than about 900 pt or taller than
   about 450 pt, say that it will not fit at 100% and offer a tighter layout.

When editing an existing figure, change its JSON and render again. Say whether the size
changed: if it did not, the user can use PowerPoint's Change Picture. If it did, they must
delete the old picture and insert the new one. Once the user has approved a figure, its
coordinates are frozen. A later request moves only the part it names, and everything else
keeps its exact position so that Change Picture keeps working.

Do not edit `palette/` or `rules.md` unless the user asks. Never commit `tools/glyphs.json`,
because it is derived from a font whose licence may not allow redistribution.

## Plots

`references/plots/` holds the reference plots, one folder per plot with its script and data.
They are the golden standard for the look of every graph. When the user asks for a plot,
open the closest reference, reuse its `apply_style` and `style_axis`, and keep the shared
look exactly: Arial Narrow bold labels, navy, red `#C80000` and black lines, 0.3 pt grid on
major and minor ticks, engineering tick labels through `EngFormatter`, a 4 in wide figure
saved as PNG at 300 dpi with `bbox_inches="tight"`. No title on a plot, and no tagline or
caption sentence on it: the slide carries the title. Every script runs on its own with
`--out fig.png` and reads its data from its own folder.

These points hold for every new plot, also where an older reference does otherwise:

- Math text uses the plot font. In `apply_style`, set `mathtext.fontset = "custom"`, with
  `mathtext.rm`, `mathtext.it` and `mathtext.bf` set to Arial Narrow bold, bold italic and
  bold.
- Symbols are italic and subscripts upright, for example $N_\mathrm{D}$ and $x$. Units in
  parentheses stay upright.
- Greek μ is U+03BC. Write "μm", never the micro sign U+00B5.
- No tick marks: `tick_params(which="both", length=0)`.
- Axis titles sit close to the axes: `labelpad = 1` on both axes.
- The frame is in front of the curves. Set every spine to `zorder 5`, so a curve never
  covers the frame.
- Transparent background: save with `transparent=True`.
- A family of curves is one hue in shades, from light to dark along the parameter, with navy
  `#0000C8` at the top value. Each label takes its curve's colour. Red stays reserved for
  problems and negatives.
- A curve label never crosses a curve or the frame. Put each label in a gap next to its
  curve, on a white rounded box, split over two lines if needed.
- Size follows the slide space. Choose the figure width W for the area and state the paste
  width, 4 × W cm. After a re-render that moves the frame within the image, place the
  picture again so that the frame stays put on the slide.

Redrawing a figure from a book:

- Trace the curves from a 300 dpi crop, calibrated on the figure's frame. Keep the trace
  script and the TSV data next to the plot script, with the source and page.
- Render with the plot frame at the book's aspect ratio.
- Check the redraw by laying it over the book figure with the frames aligned. Remove the
  book figure only after the user confirms the match.

The references are examples of style, not a catalogue of allowed plots. A slide on any
topic can get a plot: an SRAM read margin against supply, a PLL phase-noise spectrum, an
LDO load-transient waveform, a mirror's output current against output voltage. Compute the
curves from the physics or from data the user gives, choose the reference whose kind of
plot is closest (a waveform, a spectrum, a Bode plot, a corner sweep, a sketch without
axes), and draw the new plot in that style. Never refuse a plot because no reference shows
that circuit.

| Folder       | Script           | What it shows |
|--------------|------------------|---------------|
| `SQNR/`      | `SQNR.py`        | Two panels, 4 × 3 in: transient waveform over an FFT spectrum, 0.7 pt lines, navy `#1A2258` and red, black and red. The reference for any waveform or spectrum |
| `SC_filter/` | `sc_filt.py`     | One panel, 3 × 3 in, log frequency axis: black 1 pt theory curve, navy `#0000C8` 0.7 pt and red 0.5 pt dashed simulated curves. The reference for any transfer function or Bode magnitude plot |
| `SC_filter/` | `sc_filt_rc.py`  | Same frame, simulated SC filter (navy 1 pt) against its RC prototype (black 1 pt dashed), no tick marks. `--band hf` or `lf` picks the data file and the capacitor |
| `resistor_corners/` | `resistor_corners.py` | 4 × 3 in, linear axes: three 1.5 pt corner lines with a marker on every point (navy diamond, black square, red triangle), 12 pt axis labels, no tick marks, no legend. The reference for any corner or sweep plot with few points |
| `sample_hold/` | `sample_hold.py` | `--fig sh` and `th`: 4 × 3 in waveform drawings with the axes off, a 1.5 pt arrow as the time axis, a navy 1.2 pt clock below the signal, the input as a 1 pt black dotted sine and the held output as 1.5 pt segments. `--fig sinc` (4 × 3 in, linear) and `sinc_log` (3 × 3 in): the zero-order-hold roll-off as a 1.5 pt black line with gray dotted guides and 8 pt labels in rounded white boxes. The reference for any waveform sketch without axes and for annotated theory curves |
| `pole_zero/` | `pole_zero.py`   | s-plane 4 × 3 in and z-plane 4 × 4 in with the region of convergence shaded. Origin axes as 1 pt black lines, no tick labels, red "x" poles, white-filled blue circles for zeros, 14 pt axis labels, 10 pt legend in a black-edged box. Poles and zeros are given as `--poles=-1+2j,-1-2j` |
| `biquad/` | `biquad.py` | `--fig q`, `step`, `family`: 4 × 3 in comparisons of second-order and sixth-order low-pass filters, 1.5 pt lines in gray tones or 1 pt lines in black, red and navy, 12 pt axis labels, the corner frequency named in a rounded white box (8 pt), 10 pt or 8 pt legend. `--fig lpf`, `hpf`, `bpf`, `notch`: one biquad response each at 6 × 4 in as a 2 pt blue line, the one reference wider than 4 in. The reference for any theory curve comparison with a legend |
| `phase_margin/` | `phase_margin.py` | 4 × 3 in, linear axes: phase margin against damping factor, exact as a 2 pt black line, the 100 ζ rule as a 1.5 pt gray dashed line, 0.8 pt dashed guides at ζ = 0.707 and 65.5° named in rounded boxes, 12 pt labels, no legend |
| `stability/` | `stability.py` | Two stacked panels, 4 × 4 in, 12 pt labels, no tick marks. `--fig bode`: loop gain over loop phase, black 1.5 pt, 0.8 pt dashed guides at the gain crossover, at −180° and at the phase there, phase ticks at −180, −90, 0. `--fig pm`: closed-loop magnitude over step response for Q = 2 (dashed) and Q = 0.5 (solid), 12 pt tick labels, 10 pt legends. The reference for any Bode pair |

Keep the plot script in `output/build/` like the layout scripts. On this computer
`/usr/bin/python3` has neither matplotlib nor pandas, so run plot scripts with
`/opt/anaconda3/bin/python3`.

Every time a plot is delivered, tell the user: paste the PNG into PowerPoint, then set its
width to 16 cm with the aspect ratio locked. That size is part of the standard. A 4 in wide
figure shown at 16 cm is enlarged about 1.6 times, so the slide shows the 0.7 pt lines at
about 1.1 pt and the 10 pt text at about 16 pt. Resizing is fine as long as the line widths
and font sizes that appear on the slide stay at those values.

The rule behind the number is 4 cm of slide width per inch of `figsize` width. A few
references are not 4 in wide and keep the 10 pt font, so they go on the slide at a
different width: the 3 in plots (`sc_filt.py`, `sc_filt_rc.py`, `sample_hold.py --fig
sinc_log`) at 12 cm and the 6 in biquad responses (`biquad.py --fig lpf`, `hpf`, `bpf`,
`notch`) at 24 cm. Tell the user the width that goes with the figure you deliver. For a
new plot, prefer a 4 in wide figure and 16 cm. If another width W in inches is needed,
either paste it at 4 × W cm, or keep 16 cm and scale the line widths to 0.7 × W/4 pt and
the font size to 10 × W/4 pt so that the slide shows the same sizes.

## Quality control

The renderer checks that wire ends land on pins or wires, that every GND and VDD lead
arrives from the side the upright symbol expects, that the label inside every ADC or DAC
body names that symbol, that the name of every block keeps 3 pt from its outline, that every
label keeps 3 pt from wires, symbols, dots and other labels, and that every dot sits where
three or more branches meet. It also lists the wires that cross. Everything else is on you.

- One circuit is one picture. It goes into a deck at 100 %, never scaled and never rotated in
  PowerPoint. A figure that must lie in another orientation gets it from `"rotate"` in its
  JSON. Supply symbols are never added as separate pictures.
- Netlist first. Before placing anything, write the netlist in your reply: every device with
  its gate, drain and source nets, every terminal, and the input polarity. Build the wires from
  it. After rendering, read the preview back against the netlist device by device. Nothing
  else catches a wrong topology.
- Ask once when the request leaves a real choice, such as the input device type, the number
  of stages, or single-ended against differential. Offer two or three options with a
  recommended default, then proceed. Do not ask about things the rules already decide.
- Every SVG in `output/` comes out of `tools/render.py`. Never hand-write an SVG, never edit
  one, and never patch a coordinate in it. Fix the JSON and render again.
- Dots: one exactly where three or more wires or pins meet, and nowhere else. The renderer
  reports a junction without a dot, a dot that joins fewer than three branches and a dot on a
  crossing. Wires that join at a point must end on it, because two wires that run through
  each other are a crossing. The renderer cannot judge a wire that ends on the middle of a
  symbol's lead, so check those in the preview.
- Crossings: the renderer lists every pair of wires that cross, except the X of a
  cross-coupled pair. Reroute them where the circuit allows (rule 13). Never remove a
  crossing by moving a part that other figures of the same circuit share (rule 34).
- Figures of one circuit follow rule 34. Before the layout of a figure that joins earlier
  figures of the same circuit on a page or in a deck, open their layout scripts and list the
  parts that the new figure shares with them. Build the new figure from the same coordinates
  for these parts, and import them from the earlier script where that is possible. After
  rendering, put the previews side by side and compare the order of the shared parts from
  top to bottom and from left to right, their orientation and their label sides. A shared
  part that changed its place among the others is an error, also when the change removed a
  crossing. Report every crossing that the shared
  arrangement made necessary.
- Labels: the renderer measures every label box and lists each one that is closer than 3 pt
  to a wire, symbol, dot or other label. Compute each label's width in the layout script the
  way `render.py` does (the glyphs' `adv` × size / upm from `tools/glyphs.json`), and keep
  3 pt between each box and everything else. In a turned figure the boxes are measured on
  the turned geometry.
- Supplies and tails follow rules 8 and 14 exactly: VDD directly on the pin, GND on a 13.5 pt
  wire, and one horizontal tail wire that ends on both source pins.
- Placement follows rules 25 to 28: a Norton resistor straight under its current source, a
  device between the output row and GND centred with 13.5 pt wires above and below, figures
  shown together on one output row, one GND level and one shared vertical `"frame"`, and a
  Current Arrow 3 pt beside its wire with its name on the outer side, or beside the device
  body when the lead is too short for it.
- Converters follow rule 29: the tip of an ADC or DAC touches the analog wire, and the flat
  side touches the digital wire. The renderer checks only that the label inside the body
  names the symbol. It cannot see which wire is analog, so read the direction of every
  converter back against the netlist in the preview.
- Internal nodes follow rule 31: the name of a node without a terminal sits 3 pt above its
  horizontal wire or 3 pt to the right of its vertical wire, and on the opposite side only
  when that side is occupied.
- Switches follow rule 33: each carries the name of the signal that closes it, which is EN,
  EN with a bar, or P1, P2, P3 for clock phases, and never a device name such as S1. The
  label is centred on the switch, 3 pt above a horizontal one or 3 pt to the right of a
  vertical one.
- Match `references/`. Before a new layout, open the closest figure there and reuse its
  spacings: device pitch, wire length between stacked devices, label gaps. Figures that go
  into one deck share the same spacings.
- Fit the slide. The reference figures are 180 to 465 pt wide. When a circuit would need more
  than about 900 pt, choose a tighter layout before drawing it in full (one representative
  cell, fewer stages, folded routing) and say what you left out.
- Tidy output. `output/` holds `<name>.json`, `<name>.svg` and `<name>.png` per figure, plus
  `output/build/` for the scripts. Delete crops, `.svg.png` duplicates, QA iterations and
  any fallback drawings before reporting.

## Transitions: no fade-out followed by a fade-in

A line that fades out and then fades back in is useless animation. A fade-out alone or a fade-in alone
is fine. After every build or patch of a deck, and before handing it over, run
`/opt/anaconda3/bin/python3 tools/morph_check.py <deck.pptx> [N ...]` and fix every flag it reports.
It only reads the deck. Its docstring lists the checks and the model of Morph behind them.

- Fix a flag on slide N or later slides. Never edit slide N−1.
- A figure that changes between Morph slides keeps the earlier slide's exact picture (same name, same
  image bytes) on the later slide. Draw what the later slide adds as a separate layer on top, rendered in
  the same coordinates, and let it fade in. Remove parts by fading the earlier picture out over a twin
  without those parts. Never give a picture the same name with another image.
- A figure element that moves between slides breaks this. Keep it at the earlier slide's place, or make
  it a picture of its own.
- An object the earlier slide shows by an entrance effect cannot be held still by Morph. Plan the
  later slide around it (for example a Fade transition with every shared picture at the same spot).

## Slides: one way to explain a figure

cirfig_gen draws figures. It does not decide how a slide teaches with them. The pattern
below is one method that worked well. Use it when it suits the slide, not as a requirement.

- Derive the claim as a short chain of cause and effect lines, one per click, joined by
  down arrows. Each line is a plain statement with its symbol in brackets.
- The last line points with an arrow to the equation it explains, at the place where an
  earlier slide stated that equation.
- A term for the idea follows the chain and names what was just shown.
- When a slide compares two circuits, it can argue one side and keep only the circuit on
  the other.

## HTML pages: a circuit step by step

A circuit that works in phases, such as reset, integrate and count, can be explained on an
HTML page where a left and a right button step through time.
`references/step-by-step/` holds the reference pages. Open them in a browser and press the
buttons. Use this pattern when the user asks for a step-by-step or temporal explanation of a
circuit on a page.

| Page                    | What it shows |
|-------------------------|---------------|
| `single_slope.html`     | Two states, with the open reset switch in grey, and a zoom-in figure of the block Counter |
| `dual_slope.html`       | Three states, with the branch that rests in grey |
| `triple_slope.html`     | Four states over four conversions, with the parts that rest in grey, and a chart that keeps the result of every conversion |
| `zoom_incremental.html` | Three states in two phases, with a graph that has a y-axis, a Current Arrow for every current that it plots, and a transition between the two phases that zooms the y-axis in. The reference for a graph, for current arrows and for a transition |

- The pages share two files. `steps.css` holds the look of a page and its colour code.
  `steps.js` holds the same colours, the helpers that draw on the SVG, `pictures()`, which
  shows the states and the layers under and over them, `yaxis()`, which draws the axes of a
  graph, `animate()`, which plays a transition between two steps, and `stepper()`, which runs
  the buttons. A page holds only its own figure: the place of the circuit, the waveforms and a
  function `draw(step)`. Start a new page from the closest reference, and change the two
  shared files only for something that every page needs.
- One schematic per state of the circuit. The states differ only in the symbols that a phase
  changes, such as a Switch against a Switch Closed. One function in the layout script builds
  every state from the same coordinates, as `references/step-by-step/single_slope.py` does,
  so nothing moves when the page swaps one picture for another.
- The layout script also writes `<page>.marks.js`: the viewBox of each state and the points
  that the page draws on, such as a current path or the middle of a wire. The page reads them
  from there and never copies a coordinate. `tools/layout.py` has both steps: `picture()` of
  a `Figure` renders a state and returns its viewBox with its marks, and `write_marks()`
  writes the file.
- A page with several figures of one circuit keeps every shared part in the same arrangement
  in all of them (rule 34). A later figure may leave out parts and add new ones, and what it
  keeps stands in the same order as in the figure before it.
- The page shows each schematic SVG as the renderer wrote it, and all schematics of a page at
  one scale. It draws on a layer under the schematic (the translucent line along a current
  path) and on a layer over it (a logic level, the result). It never edits the SVG.
- A block stays a block in the circuit. When the page also explains the inside of a block, the
  inside is a schematic of its own in a zoom-in figure under the circuit: a frame centred on
  the block and joined to it by a wedge, with the wedge and the frame in one light fill. The
  wedge and the frame are drawn at 80 % opacity, so the zoom-in area is clearly visible and
  stays lighter than the circuit. The block keeps its white fill. `single_slope.html` shows
  its counter in this way.
- A part that rests is grey: a branch whose switch is open, with its source, its names and its
  wires, and an open switch in a bridge. The layout script writes a mark `rest` for each
  state, with a box around each part that rests in it. A box ends on the edge of a junction
  dot, so the dot and the working wires stay outside. The page shows the picture of the state
  twice: at full strength outside the boxes, and at 28 % inside them, which turns its black
  into the grey `#b8b8b8`. Each of the two areas is a clip path that holds one path, and the
  boxes of a state do not overlap. Do not use a mask for it, because Safari leaves out thin
  vertical lines of a picture that is shown through a mask. `pictures()` in `steps.js` does
  this for every state that has the mark.
- The input of the circuit has one colour everywhere. A label beside the buttons names it,
  such as Voltage Input V<sub>IN</sub>, and its name in the circuit has the same colour
  while its branch works. The layout script gives that label the colour in the states in
  which the branch works, with `colour=` of the label helper (rule 17). In the other
  states the label is black, and the page shows it in grey with its branch.
- A current that the page explains is drawn in the schematic with its direction and its
  name. This holds for every current that has a trace among the waveforms. The current of a
  source has both in the Current Source and its label. Every other current, such as the
  current into a battery or through a feedback resistor, gets a Current Arrow beside its
  wire with its name on the outer side (rule 28). The arrow points in the direction in which
  the current counts as positive, and it stands at the same place in every state. It does
  not turn when the current changes its sign, and a negative value shows among the
  waveforms. The arrow and the name take the colour that the current has among the
  waveforms, in the states in which the current flows: the layout script sets `"colour"` on
  the symbol and `colour=` on the label. In the other states both are black, and the box of
  the mark `rest` holds them, so the page shows them in grey. The page draws no arrow of
  its own on a wire. `arrow()` of a `Figure` in `tools/layout.py` places the arrow and its
  name with their gaps, gives both the colour of its `colour=` and returns the box around
  them, which serves as their part of the mark `rest`.
- A left and a right button select the step, and the label between them names what a step
  is, such as Clock. The step number is written with two digits, such as Clock 01, so the
  buttons keep their place when the number grows. A Play button runs through the steps. The
  whole figure is drawn from the step number, so any step can be opened directly.
- The waveforms stand beside the circuit and are drawn only up to the selected moment. Each
  trace carries the name that its node, its terminal or its Current Arrow has in the
  schematic. That name is a symbol and never a formula. The current through a feedback
  resistor R_F is I_F, and not I_PD − I_DAC, also where it is that difference.
- Traces with one unit share one graph. The graph has a y-axis at its left edge, with a tick
  and its number for every value and the unit over the top number, and its time axis lies on
  the zero of the y-axis. `yaxis()` in `steps.js` draws both. Do not stack several graphs
  that have no axis of their own, because the reader cannot tell where each of them starts.
  A logic signal, such as a clock or a bit, is a row under the graph with its name at its
  left end.
- A graph has no legend. Each trace carries its name right beside it, in the colour of the
  trace: at the end of a line, or inside a bar or an area. A name that moves with the end of
  its trace gets a box in the background colour behind it, so that no grid line crosses it.
- Every quantity that has a name has a mark of its own, whose value reads on the y-axis: a
  line, or a bar from the zero line for each interval in which the quantity is constant. The
  area between two traces is no such mark. The difference of two traces is therefore drawn
  once more, as a mark of its own.
- No step falls on an event. In `single_slope.html` the clock rises at every whole period, EN
  and the crossing fall on half periods, and each step shows the circuit a quarter period
  after its clock edge.
- The relation that decides what happens next is written near the graph as an inequality,
  such as V_RAMP < V_IN. The event that ends a phase gets a dot and a dotted guide.
- The figure rules of `CLAUDE.md` hold on the page: labels of one to three words, no
  explanatory sentences, and one colour code that every element follows.
- Take a screenshot of the page with a headless browser at several steps and look at each:
  at least one step per state, and the steps before and after every event. A hash such as
  `#single-13` opens the page at that step.
- Look at the same steps in Safari too, in a window on the screen. A headless browser and an
  off-screen snapshot of the Safari engine both draw a page correctly that Safari then shows
  with parts missing, such as the vertical line of a + sign in a picture behind a mask.
  `tools/safari_shot.swift` opens the page in such a window and saves what the screen shows:

  ```
  swiftc -O tools/safari_shot.swift -o output/build/safari_shot
  output/build/safari_shot references/step-by-step/single_slope.html output/build/single-13.png single-13
  ```

  The third argument is the hash of the step, and a width and a height of the window may follow.

  It runs on macOS with the Xcode command line tools. Without them, ask the user to open the
  page in Safari and say so in the reply.

Keep the page, a copy of `steps.js` and `steps.css`, its schematic states, its marks file and
the layout script together in one folder, `output/<name>/`, because the page loads the other
files by relative path.

### A transition between two steps

A step is drawn at once. The exception is a step that changes the scale of a graph, such as
the step between two phases whose currents differ by a factor of a hundred. Drawn at once,
the new graph looks like another graph, and the reader cannot see that it shows a part of
the old one. Such a step plays a transition that zooms the axis in. `zoom_incremental.html`
does this between clock 9 and clock 10, where the y-axis goes from 32 µA to 1 µA for each
tick. Do not animate a step that keeps its scale.

The transition shows one change after the other, in this order:

1. A band marks the range of the old graph that the new graph will show.
2. The axis zooms in continuously. The band grows into the whole graph, the ticks move
   apart and finer ticks fade in between them, and the traces outside the range leave the
   graph through its edge.
3. The time axis moves on, when the new phase starts its own time. The traces slide out
   under the y-axis, and the circuit, the rows and the captions change into those of the
   new phase.
4. The time of the new phase runs up to the moment of the new step.

These rules hold for every transition:

- It starts on the drawing of the step before and ends exactly on the drawing of the step
  after. The page builds both drawings and moves their parts, so its draw functions return
  the groups that they drew, as `search()` and `fine()` of the reference do. The transition
  adds only the band and a magnifier at its end, and both are gone before it ends.
- The step back plays it backward. A step that is opened directly, or reached from any
  other step, is drawn at once. `stepper()` passes the step before to the draw function for
  this, and `animate()` runs the frames. Play waits until the transition has ended.
- What carries over keeps a mark with its value the whole time. In the reference the 0.4 µA
  is a line with a label, then a bar that grows under that label, then the bar with a tick
  for its value on the new y-axis.
- What both steps share stays in place and never fades, such as the row of the clock and
  the time axis. Give the rows the same heights in both phases for this.
- Where a name takes the place of another, the old name fades out before the new one fades
  in, because two names over each other cannot be read. No element fades out and then in
  again (see Transitions above).
- The circuit changes through `mix()` of `pictures()`. The picture of the later state
  appears over the earlier one, and the earlier one fades after it. The parts that both
  states share keep their full strength, and only the parts that differ change.
- A transition starts only on a button or on Play. It also plays when the system asks for
  reduced motion, because it carries the explanation of the step.

A transition uses only the techniques of the reference, which are checked in Safari:

- A moving part shows through a clip path: the graph, the rows right of the y-axis, and the
  new traces up to the running time. Never use a mask, as for the grey parts above.
- A trace that the zoom stretches keeps its line width through
  `vector-effect="non-scaling-stroke"`.
- A glow is a pair of wider, translucent lines under a line. A filter is not checked in
  Safari, so do not use one without looking at the result there.
- Everything else is a transform or an opacity on a group.

Check a transition before reporting:

- The frame function reads only its progress p, from 0 to 1, and never the clock. The hash
  `#zoom-10@0.45` therefore holds the transition into step 10 at p = 0.45. Take a
  screenshot of at least one frame for each of its stages and look at each, with a headless
  browser and with `tools/safari_shot.swift`.
- Compare the frame at p = 1 with the step itself, pixel by pixel. The two must be equal.
  The frame at p = 0 may differ from the step before only in the antialiasing of the
  stretched traces.
- Headless Chrome with a virtual time budget does not run the frames. To check the run,
  make a temporary copy of the page in `output/build/` with a `<base href>` to the folder of
  the page, replace `requestAnimationFrame` in it by a clock of its own, and let a script
  press the buttons. The run forward must end on the later step, the run backward on the
  earlier step, and a second press during the run must draw the step that it asks for.
- No capture shows the pace of the running transition. Say so in the reply, so the user
  watches it once in their browser.

## Layout JSON

```json
{
  "name": "PMOS-input Current-Mirror OTA",
  "symbols": [{"id": "M1", "type": "PMOS", "left": 122.8699, "top": 185.9232, "flip": false}],
  "wires":   [[160.0, 170.1733, 160.0, 188.1733]],
  "dots":    [[220.0, 170.1733]],
  "labels":  [{"runs": [["M", "main"], ["1", "sub"]], "x": 164.5, "y": 214.1319, "align": "left"}]
}
```

- `type` is a `name` from `palette/palette.csv`. `flip` mirrors the symbol horizontally.
- Optional `"rot": 90` on a symbol turns that one symbol a quarter turn clockwise about the
  centre of its unturned frame. `left` and `top` still give the unturned frame, and `flip` is
  applied first. The left pin becomes the top pin and the right pin becomes the bottom pin.
  90 is the only value. Use it to stand a Resistor, Capacitor or Switch in a vertical wire,
  as `references/Thevenin_Norton/norton.json` does with its resistor. In a schematic, never
  turn a transistor (rule 6) or a symbol with signs or letters inside. A Current Arrow H
  with `"flip": true` and `"rot": 90` points up, which no palette symbol does.
- `wires` are `[x1, y1, x2, y2]`, horizontal or vertical. The only diagonals are the two
  crossing wires of a cross-coupled pair (see `references/`).
- Each wire end gets a butt or round cap from what it touches (`rules.md` rule 9). The
  renderer picks it.
- Optional `"edge_ends": [[140.0, 118.0]]` lists only wire ends on a straight edge drawn outside
  the figure. Ends on the figure's own symbols are found automatically and must not be listed.
- Optional `"blocks": [{"id": "CNT", "left": 430.0, "top": 63.7, "width": 86.4, "height": 44.0,
  "runs": [["Counter", "main"]]}]` draws a circuit function that has no palette symbol as a
  rectangle with its name inside (rule 30). `left`, `top`, `width` and `height` give the centre
  line of the outline, and `runs` is the name, written as in a label. The renderer centres
  the name and reports one that comes closer than 3 pt to the outline. A wire may end
  anywhere on a side. Such an end is found automatically and must not be listed.
- A label's `x` is its left edge (`"align": "left"`) or right edge (`"align": "right"`), and
  `y` is the line it is vertically centred on. `"main"` runs are italic, `"sub"` runs are
  upright subscripts, and `"bar"` runs are main letters under a bar, for a complement such as
  the inverse of EN (rule 32). Use "−" (U+2212) for minus.
- Optional `"colour": "#1764c4"` on a label is its fill, written as `#rrggbb`. A label
  without it is black. Use it only for a name on a step-by-step HTML page (rule 17), never
  in a figure for a slide.
- A symbol of the type Current Arrow or Current Arrow H takes the same optional `"colour"`,
  for the arrow of a current on a step-by-step HTML page. No other symbol takes a colour.
- The frame is arbitrary. The renderer adds the 3 pt margin.
- Generated figures go in `output/`.

### Turning a figure

Optional `"rotate": 90` at the top level turns the finished figure clockwise by 90, 180 or
270 degrees about the origin. The default is 0, and a figure without the key renders exactly
as before. Every coordinate in the JSON stays in the unturned frame. The renderer turns the
geometry, runs every check on the turned figure and fits the viewBox to it. The SVG is the
turned figure and goes into the deck unturned at 100 %. Turning the whole figure keeps every
drain and source in place, so it does not break rule 6, which is about one symbol.

- Wires, dots, edge ends, transistors and other device bodies turn with the figure. A Voltage
  Node turns too. It is a ring, so only its position changes. A Current Arrow turns, because
  the current turns with the circuit.
- GND and VDD stay upright. Give each one's `left` and `top` as if it were upright in
  the unturned frame, with its pin on the wire end or lead. The renderer turns the pin and
  draws the symbol upright about it. The lead must reach the pin from the side the upright
  symbol expects: from above for GND, from below for VDD. The renderer reports
  any supply whose lead arrives from another side and never draws a supply sideways. In the
  unturned frame, the lead leaves a GND pin in this direction:

  | rotate | GND lead leaves its pin toward | VDD lead leaves its pin toward |
  |--------|--------------------------------|--------------------------------|
  | 90     | −x                             | +x                             |
  | 180    | +y                             | −y                             |
  | 270    | +x                             | −x                             |

  Rule 8 still holds in the turned figure: a GND hangs on a 13.5 pt wire below its pin, so a
  lead that turns sideways reaches its GND through a wire that bends once.
- Voltage Source, Voltage Source H and Voltage Source Inv are swapped for the variant whose +
  sign lies where the turned + lies. The signs stay upright, and the three share one box and
  one set of pins.
- Amp, Amp Inv, Gm, Comp, Comp Signs, FD OpAm, Sum, DFF, DFF QB and the waveform symbols (Clock, Pure-Sine,
  Pseudo-Sine, Noise, ECG, APW, Non-Overlap) carry signs, letters or a time axis. They cannot
  be turned, and the renderer reports them.
- Labels stay upright text. The anchor at `x`, `y` turns with the figure, and the side of the
  label that faced the anchor keeps facing it:

  | rotate | `"align": "left"`                 | `"align": "right"`                |
  |--------|-----------------------------------|-----------------------------------|
  | 90     | hangs below the anchor            | stands above the anchor           |
  | 180    | becomes `"right"`                 | becomes `"left"`                  |
  | 270    | stands above the anchor           | hangs below the anchor            |

  A label below or above its anchor is centred on it across, and its glyph outline ends on
  the anchor. A device label 3 pt to the right of a lead therefore ends up 3 pt below the lead
  after a 90 degree turn. Its box spans the advance widths across, as in the layout script,
  and the glyph outlines from top to bottom.

## Common pins

Offsets in pt from the symbol's top-left corner, unflipped. For a flipped symbol use
x' = width − x.

`palette/pins.json` holds the named pins of every symbol in this frame. `pins(symbol)` in
`tools/render.py` returns them for a placed symbol, with its `left`, `top`, `flip` and `rot`
applied. A layout script reads its pins from there and does not copy numbers. `pins` also
answers for a symbol that is not placed, such as `pins(dict(type='Capacitor'))`, which gives
the distance between two pins before the symbol has a place. `reach(kind, pin)` in
`tools/layout.py` returns how far the drawing of a symbol reaches from one of its pins to the
left, to the right, up and down, with the line width, the flip and the turn. It is measured on
the symbol SVG. Use it to stand a name 3 pt beside a body that has no lead there, such as the
open blade of a Switch. `DOT_OUT` in `tools/layout.py` is the radius of a junction dot. A symbol
without leads gets points on its outline: the Comp gets two input rows at the spacing of the
Amp, the FD OpAm gets its inputs and outputs on the rows of its signs, and the PAD and the
Box-X get the middle of each side. Update the file when the drawing of a symbol changes.

| Symbol         | Size (pt)      | Pins |
|----------------|----------------|------|
| NMOS           | 39.40 × 56.60  | gate (2.251, 28.296), drain (37.149, 2.252), source (37.149, 54.348) |
| PMOS           | 39.38 × 56.56  | gate (2.250, 28.209), source (37.130, 2.250), drain (37.130, 54.310) |
| Current Source | 35.14 × 35.14  | top (17.570, 2.250), bottom (17.570, 32.890) |
| Current Source Inv | 35.14 × 35.14 | top (17.570, 2.250), bottom (17.570, 32.890). The Current Source with its arrow pointing up, since symbols cannot be flipped vertically |
| Voltage Source | 35.14 × 35.14  | + top (17.570, 2.250), − bottom (17.570, 32.890). DC source, + on top |
| Voltage Source H | 35.14 × 35.14 | + left (2.250, 17.570), − right (32.890, 17.570). The same source lying down; flip it to put + on the right |
| Voltage Source Inv | 35.14 × 35.14 | − top (17.570, 2.250), + bottom (17.570, 32.890). The upright source with − on top, since symbols cannot be flipped vertically |
| Resistor S     | 19.20 × 9.15   | left (1.239, 4.538), right (17.961, 4.575). The Resistor at 55 % with the same 3 pt line, for a small device resistance such as r_o beside a cell. Turn it with "rot": 90 |
| Switch Closed  | 40.00 × 24.90  | left (2.248, 18.581), right (37.752, 18.581), the outer edges of the two contact rings. The Switch with its blade lying on both contacts, for a phase in which the switch conducts. It has the frame and the pins of the Switch, so one replaces the other without moving a wire |
| Diode H        | 47.92 × 27.04  | anode left (4.000, 13.533), cathode right (43.920, 13.533). The Diode lying down, pointing right. Flip it to point left |
| Current Arrow  | 14.10 × 26.00  | no pins. A free-standing arrow pointing down (3 pt shaft, filled head as on the Summer), placed beside a wire with a 3 pt gap to mark a current direction. It is never part of a wire |
| Current Arrow H | 26.00 × 14.10 | no pins. The same arrow pointing right; flip it to point left |
| NPN            | 42.00 × 53.40  | base (3.999, 26.700), collector top (38.001, 4.003), emitter bottom (38.001, 49.397) |
| PNP            | 42.01 × 53.36  | base (4.000, 26.680), emitter top (38.010, 4.000), collector bottom (38.010, 49.360) |
| Amp Inv        | 72.52 × 57.65  | in− top (2.250, 14.212), in+ bottom (2.250, 43.116), out (70.270, 28.821), each the end of a lead. The Amp with the − input on top, since symbols cannot be flipped vertically. Use it when the feedback runs above the amplifier. The Amp has the same frame and pins, with the + input on top |
| Comp Signs     | 72.52 × 57.65  | in+ top (2.250, 14.212), in− bottom (2.250, 43.116), out (70.270, 28.821), each the end of a lead. The comparator with input and output leads and the Sum symbol's signs (2.17 pt, butt ends), + on top. It has the frame and the pins of the Amp. The Comp is the bare triangle without leads and signs, whose inputs land on its left edge |
| Gm             | 41.20 × 76.40  | in+ (3.000, 23.000), in− (3.000, 53.400), sink (38.200, 23.000), source (38.200, 53.400), each on the trapezoid's edge. The transconductor: + and − at the inputs, − and + at the outputs, drawn as the Sum symbol's signs (2.17 pt, butt ends). Write g_m inside as a figure label |
| ADC            | 69.50 × 50.00  | analog in (3.000, 25.000), the tip. Digital out (66.500, 25.000), the middle of the flat side. The body carries no text. Write ADC inside as a figure label on the pin row, its left edge 17.5 pt from the tip (x = left + 20.5). The pointed side faces the analog side (rule 29). Flip it when the signal runs right to left, and then the label's right edge is 17.5 pt from the tip |
| DAC            | 69.50 × 50.00  | digital in (3.000, 25.000), the middle of the flat side. Analog out (66.500, 25.000), the tip. The ADC mirrored. Write DAC inside as a figure label on the pin row, its right edge 17.5 pt from the tip (x = left + 49.0, align right). Flip it when the signal runs right to left, and then the label's left edge is 17.5 pt from the tip |
| VDD            | 22.90 × 16.70  | pin (11.447, 14.905), the bottom of the stem |
| GND            | 14.80 × 14.60  | pin (7.400, 1.799), the middle of the top bar |
| Voltage Node   | 12.60 × 12.60  | centre (6.300, 6.300). A wire ends on the ring's centre line, 3.242 from the centre. The ring's outer edge is 4.742 from the centre. |

NMOS and PMOS gates are on the left and the drain/source leads on the right. Flip a
transistor to put its gate on the right. The PMOS gate pin is the left edge of its bubble.
