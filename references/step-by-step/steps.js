'use strict';
/* Shared by the step-by-step pages: the colour code, the helpers that draw on the SVG, the pictures of the states
   with their resting parts in grey, and the step buttons. A page loads steps.css, its marks file and this file, and
   then draws its own figure in a function draw(step). Copy this file and steps.css with the page. */
const NS = 'http://www.w3.org/2000/svg';
/* The colour code, as in steps.css: sig for the input, fix for what the circuit itself adds, bad for an error and
   mute for idle parts. zoom and rule are the fill and the outline of a zoom-in area. */
const C = {bad: '#d92d20', sig: '#1764c4', fix: '#0b8a5f', mute: '#7b8794', ink: '#111827', ink2: '#475467', zoom: '#f0f3f7', rule: '#d0d5dd'};

function el(tag, attrs, parent, text) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (text != null) e.textContent = text;
  return parent.appendChild(e);
}
/* Text with subscripts: 'V_{IN}' sets IN as a subscript. */
function txt(parent, x, y, s, cls, attrs) {
  const t = el('text', Object.assign({x, y, class: cls}, attrs), parent);
  let down = false;
  s.split(/(_\{[^}]*\})/).forEach(part => {
    if (!part) return;
    const m = part.match(/^_\{(.*)\}$/);
    if (m) { el('tspan', {dy: 4, 'font-size': '72%'}, t, m[1]); down = true; }
    else { el('tspan', down ? {dy: -4} : {}, t, part); down = false; }
  });
  return t;
}
const poly = pts => pts.map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ' ' + p[1].toFixed(1)).join('');
const path = (parent, pts, attrs) => el('path', Object.assign({d: poly(pts), fill: 'none', 'stroke-width': 2.5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round'}, attrs), parent);
const line = (parent, x1, y1, x2, y2, attrs) => el('line', Object.assign({x1, y1, x2, y2, 'stroke-width': 1.5}, attrs), parent);
const dot = (parent, x, y, r, colour) => el('circle', {cx: x, cy: y, r, fill: colour, stroke: '#fff', 'stroke-width': 2}, parent);

/* The axes of a graph. The y-axis stands at the left edge x0, with a tick and its number for every value of ticks
   and the unit over the top number. Y maps a value to the page. The time axis runs from x0 to x1 on the zero of the
   y-axis, or on its lowest tick when the ticks do not hold zero, and a grid line runs along every other tick.
   Draw the axes before the traces, so that the traces lie over the grid lines. */
function yaxis(parent, x0, x1, Y, ticks, unit) {
  const lo = Math.min(...ticks), hi = Math.max(...ticks), base = lo <= 0 && hi >= 0 ? 0 : lo;
  ticks.forEach(v => {
    if (v !== base) line(parent, x0, Y(v), x1, Y(v), {stroke: C.rule, 'stroke-width': 1});
    line(parent, x0 - 5, Y(v), x0, Y(v), {stroke: C.ink2});
    txt(parent, x0 - 9, Y(v) + 5, String(v).replace('-', '−'), 'tick', {'text-anchor': 'end'});
  });
  txt(parent, x0 - 9, Y(hi) - 17, unit, 'tick', {'text-anchor': 'end'});
  line(parent, x0, Y(hi), x0, Y(lo), {stroke: C.ink2});
  line(parent, x0, Y(base), x1, Y(base), {stroke: C.ink2});
}

/* The pictures of a circuit: one SVG per state at the same place, so nothing moves when the state changes.
   states is the table CIR of the marks file, with the viewBox and the marks of each state, and P maps a point of a
   picture, in pt, to the page. Each SVG is shown as the renderer wrote it. The page draws on two layers, under and
   over the pictures. Returns {under, over, show}. show(name) empties both layers, shows the picture of that state
   alone and returns its marks.

   A part that rests in a state is grey. The mark rest of the state holds a box around each such part, as two
   corners. The picture of the state is shown twice: at full strength outside the boxes, and at 28 % inside them,
   which turns its black into the grey #b8b8b8. Each of the two areas is a clip path that holds one path. The area
   outside the boxes is the frame of the picture and the boxes with the even-odd rule, so the boxes of a state must
   not overlap. Do not use a mask for it: Safari leaves out thin vertical lines of a picture that is shown through
   a mask. A state without the mark rest, or with no box in it, is shown once and whole. */
function pictures(svg, states, P) {
  const defs = el('defs', {}, svg), under = el('g', {}, svg), pics = {};
  const corners = (a, b) => `M${a[0]} ${a[1]}H${b[0]}V${b[1]}H${a[0]}z`;   // a box as a closed part of a path
  for (const name in states) {
    const [x, y, w, h] = states[name].viewBox, rest = states[name].marks.rest || [];
    const a = P([x, y]), b = P([x + w, y + h]), at = {href: name + '.svg', x: a[0], y: a[1], width: b[0] - a[0], height: b[1] - a[1]};
    let boxes = '';
    for (let k = 0; k < rest.length; k += 2) boxes += corners(P(rest[k]), P(rest[k + 1]));
    pics[name] = el('g', {}, svg);
    if (!boxes) { el('image', at, pics[name]); continue; }
    el('path', {d: corners(a, b) + boxes, 'clip-rule': 'evenodd'}, el('clipPath', {id: name + '-work'}, defs));
    el('path', {d: boxes}, el('clipPath', {id: name + '-rest'}, defs));
    el('image', Object.assign({'clip-path': `url(#${name}-work)`}, at), pics[name]);
    el('image', Object.assign({'clip-path': `url(#${name}-rest)`, opacity: .28}, at), pics[name]);
  }
  const over = el('g', {}, svg);
  const show = name => {
    under.textContent = over.textContent = '';
    for (const k in pics) pics[k].setAttribute('visibility', k === name ? 'visible' : 'hidden');
    return states[name].marks;
  };
  return {under, over, show};
}

/* The Play button and the left and right buttons of the figure fig, for the steps 0 to n. draw(step, from) draws
   one step. Play shows one step every ms milliseconds and rests on the last one before it starts again. The left
   button goes one step back and the right button one step on, and either one stops Play. The step number is
   written with two digits, so the buttons keep their place. The hash #<id of the figure>-7 opens step 7, which is
   how a preview of one step is taken.
   from is the step that the figure showed before, and -1 for the first drawing. A page that plays a transition
   between two steps reads it there. Such a draw returns the transition, an object {ms, stop}: Play waits ms
   milliseconds longer before the next step, and the buttons call stop() before they draw another step. A draw
   without a transition returns nothing. */
function stepper(fig, n, ms, draw) {
  const btn = fig.querySelector('button'), [prev, next] = fig.querySelectorAll('.step'), out = fig.querySelector('output');
  let s = -1, t = 0, on = false, move = null;
  const set = k => {
    const from = s;
    s = Math.max(0, Math.min(n, k));
    out.textContent = String(s).padStart(2, '0');
    prev.disabled = s === 0;
    next.disabled = s === n;
    if (move) move.stop();
    move = draw(s, from) || null;
    return move ? move.ms : 0;
  };
  const run = more => { t = setTimeout(() => run(set((s + 1) % (n + 1))), (s === n ? 2200 : ms) + (more || 0)); };
  const play = k => { on = k; clearTimeout(t); btn.textContent = k ? 'Pause' : 'Play'; if (k) run(); };
  btn.addEventListener('click', () => play(!on));
  prev.addEventListener('click', () => { play(false); set(s - 1); });
  next.addEventListener('click', () => { play(false); set(s + 1); });
  const h = new RegExp('^#' + fig.id + '-(\\d+)$').exec(location.hash);
  set(h ? +h[1] : 0);
}
