"""Animated traveller markers for the map: hand-drawn SVG with SMIL animation, engraving-like, hand-coloured.

py -3 -I -X utf8 tools/build_markers.py  ->  proto/map/img/markers/<name>.svg

Every marker: viewBox 0 0 96 96, faces east (flip with CSS scaleX(-1)), ground line at y~88, transparent,
loops forever, no ids (safe to inline several), pausable with svg.pauseAnimations().
"""
import os

OUT = os.path.join(os.path.dirname(__file__), '..', 'proto', 'map', 'img', 'markers')

INK, PAPER, BROWN, RED, GREEN, GOLD = '#1B2530', '#F4EEDC', '#6B4A2E', '#9E3B2E', '#3F5B45', '#C9A04A'
SEA, SEA2, SNOW, SNOWSH, NAVY, GREY = '#2F7385', '#6FA2AE', '#FFFFFF', '#B8CAD6', '#3F4A6B', '#8A8578'
EASE = '.45 0 .55 1'


def spl(n):
    return ';'.join([EASE] * (n - 1))


def rot(vals, cx, cy, dur, begin=0, linear=False):
    v = ';'.join(f'{a} {cx} {cy}' for a in vals)
    mode = 'calcMode="linear"' if linear else f'calcMode="spline" keySplines="{spl(len(vals))}"'
    return (f'<animateTransform attributeName="transform" type="rotate" values="{v}" dur="{dur}s" '
            f'begin="{begin}s" repeatCount="indefinite" {mode}/>')


def spin(cx, cy, dur):
    return (f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" '
            f'dur="{dur}s" repeatCount="indefinite"/>')


def move(vals, dur, begin=0, linear=False):
    v = ';'.join(vals)
    mode = 'calcMode="linear"' if linear else f'calcMode="spline" keySplines="{spl(len(vals))}"'
    return (f'<animateTransform attributeName="transform" type="translate" values="{v}" dur="{dur}s" '
            f'begin="{begin}s" repeatCount="indefinite" {mode}/>')


def svg(body, title, vb=(0, 0, 96, 96)):
    x, y, w, h = vb
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w} {h}" width="{w}" height="{h}">'
            f'<title>{title}</title>'
            f'<g stroke="{INK}" stroke-linejoin="round" stroke-linecap="round">{body}</g></svg>\n')


def puffs(x, y, dx, dy, r0, r1, dur, n=3, fill=PAPER, stroke=INK, op=.85):
    """Smoke, dust or snow puffs: grow, drift and fade, staggered."""
    s = ''
    for i in range(n):
        b = -dur * i / n
        s += (f'<circle cx="{x}" cy="{y}" r="{r0}" fill="{fill}" stroke="{stroke}" stroke-width=".9" opacity="0">'
              f'<animate attributeName="r" values="{r0};{r1}" dur="{dur}s" begin="{b}s" repeatCount="indefinite"/>'
              f'<animate attributeName="opacity" values="{op};{op};0" keyTimes="0;.4;1" dur="{dur}s" begin="{b}s" repeatCount="indefinite"/>'
              f'<animate attributeName="cx" values="{x};{x + dx}" dur="{dur}s" begin="{b}s" repeatCount="indefinite"/>'
              f'<animate attributeName="cy" values="{y};{y + dy}" dur="{dur}s" begin="{b}s" repeatCount="indefinite"/></circle>')
    return s


def ticks(y, dur, color=INK, step=16, length=6, width=1.1, op=.55):
    """Road marks sliding back: the ground moves, the vehicle stays."""
    lines = ''.join(f'<path d="M{x} {y}h{length}"/>' for x in range(-16, 112, step))
    return (f'<g stroke="{color}" stroke-width="{width}" opacity="{op}">'
            f'<g>{lines}{move(["0 0", f"-{step} 0"], dur, linear=True)}</g></g>')


def wheel(cx, cy, r, dur, n=8, rim=PAPER):
    spokes = ''.join(
        f'<path d="M{cx} {cy}L{cx + r * c:.2f} {cy + r * s:.2f}"/>'
        for c, s in [(__import__('math').cos(6.2832 * k / n), __import__('math').sin(6.2832 * k / n)) for k in range(n)])
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{rim}" fill-opacity=".55" stroke-width="2.4"/>'
            f'<g stroke-width="1.1">{spokes}{spin(cx, cy, dur)}</g>'
            f'<circle cx="{cx}" cy="{cy}" r="{r - 1.6}" fill="none" stroke-width=".6"/>'
            f'<circle cx="{cx}" cy="{cy}" r="1.8" fill="{INK}"/>')


def horse(x, y, s, dur, extra='', color=BROWN):
    """A galloping horse in local coords 0..40 x -2..32 (ground at 32), facing east."""
    def leg(hx, a, b, far=False):
        c = '#3A2A1C' if far else color
        return (f'<path d="M{hx} 16 l1.2 7.5 l-1 7.4 h1.8" fill="none" stroke="{c}" stroke-width="2.6"/>'
                .replace('/>', '>' + rot([a, b, a], hx, 16, dur) + '</path>'))
    legs_far = leg(12, -22, 24, True) + leg(27, 24, -20, True)
    legs_near = leg(15, 24, -22) + leg(29, -20, 26)
    body = (f'<path d="M8 12 C9 7 15 7 20 8 C25 8 29 7 31 11 C32 15 30 19 25 19 L13 19 C9 19 7 17 8 12Z" fill="{color}" stroke-width="1.2"/>'
            f'<path d="M27 11 C28 6 30 3 32 1 C33 0 35 0 36 1 L40.5 6 C41.2 8 39.4 9.2 38 8 L34.5 6.4 C33 8.5 31.5 12 30.5 14Z" fill="{color}" stroke-width="1.2"/>'
            f'<path d="M32 1.2 32.6 -2.2 34.2 .6" fill="{color}" stroke-width="1"/>'
            f'<path d="M31.5 1.5 C29.5 4 28.3 7 27.2 10.5" fill="none" stroke-width="2.4"/>'
            f'<path d="M8.5 11.5 C3.5 11.5 1.2 17 2 24 C3.5 20 6 17.5 8.5 16Z" fill="{INK}" stroke-width=".8"/>'
            f'<circle cx="35.6" cy="3.2" r=".7" fill="{PAPER}" stroke="none"/>'
            f'<path d="M14 17.5c3 .8 7 .8 10 0M17 10c2-.6 4-.6 6 0" fill="none" stroke-width=".6" opacity=".7"/>')
    bob = move(['0 0', '0 -1.1', '0 0', '0 -1.1', '0 0'], dur)
    return (f'<g transform="translate({x} {y}) scale({s})"><g>{legs_far}{body}{legs_near}{extra}{bob}</g></g>')


def sail(x, y, w, h, b):
    l, r = x - w / 2, x + w / 2
    return (f'M{l} {y}L{r} {y}C{r + b} {y + h * .35} {r + b} {y + h * .7} {r - .5} {y + h}'
            f'L{l + .5} {y + h}C{l + b} {y + h * .7} {l + b} {y + h * .35} {l} {y}Z')


def sails(x, specs, dur, begin=0):
    out = ''
    for (y, w, h) in specs:
        d0, d1 = sail(x, y, w, h, 2.2), sail(x, y, w, h, 3.6)
        out += (f'<path d="{d0}" fill="{PAPER}" stroke-width="1.3">'
                f'<animate attributeName="d" values="{d0};{d1};{d0}" dur="{dur}s" begin="{begin}s" repeatCount="indefinite" '
                f'calcMode="spline" keySplines="{spl(3)}"/></path>'
                f'<path d="M{x - w / 2 + 2} {y + 2}c1 {h * .3} 1 {h * .6} 0 {h - 3}M{x - w / 2 + 4} {y + 2}c1 {h * .3} 1 {h * .6} 0 {h - 3}" '
                f'fill="none" stroke-width=".6" opacity=".6"/>'
                f'<path d="M{x - w / 2 - 1} {y}h{w + 2}" stroke-width="1.6"/>')
    return out


def waves(y, color, dur, crest=True, amp=3):
    d = f'M-32 {y}' + ''.join(f'q8 -{amp} 16 0' for _ in range(10)) + f'V100H-32Z'
    c = ''
    if crest:
        c = ''.join(f'<path d="M{x} {y - .5}q4 -2.4 8 -1.8" fill="none" stroke="{SNOW}" stroke-width="1.2"/>'
                    for x in range(-28, 128, 16))
    return (f'<g><path d="{d}" fill="{color}" stroke="{INK}" stroke-width="1.2"/>{c}'
            f'{move(["0 0", "-16 0"], dur, linear=True)}</g>')


# ---------------------------------------------------------------- frigate (Pallada)
def frigate():
    hull = (f'<path d="M9 63 L20 63 L21 58 L9 57Z" fill="#2A2320" stroke-width="1.2"/>'
            f'<path d="M9 63 L87 63 C85 70 80 76 72 79 L24 79 C16 77 11 71 9 63Z" fill="#2A2320" stroke-width="1.4"/>'
            f'<path d="M11.5 67.5 L85 67.5 L83.5 71.5 L13.5 71.5Z" fill="{PAPER}" stroke-width=".8"/>'
            + ''.join(f'<rect x="{x}" y="68.4" width="3" height="2.4" fill="{INK}" stroke="none"/>' for x in range(17, 82, 6))
            + f'<path d="M86 63 L96 54" stroke-width="2"/><path d="M84 64.5 l5 -2" stroke="{GOLD}" stroke-width="1.6"/>')
    masts = f'<path d="M66 63V15M48 63V5M28 63V17" stroke-width="2"/>'
    sl = (sails(48, [(9, 16, 11), (22, 20, 13), (37, 24, 16)], 2.6)
          + sails(66, [(18, 14, 10), (30, 18, 12), (44, 21, 14)], 2.6, -.4)
          + sails(28, [(21, 11, 9), (32, 14, 11)], 2.6, -.8)
          + f'<path d="M28 46 L28 61 L13 61 L17 46Z" fill="{PAPER}" stroke-width="1.2"/>'
          + f'<path d="M67 22 L94 55 L71 57Z" fill="{PAPER}" stroke-width="1.2"/>')
    p0, p1, p2 = 'M48 5 C54 3 58 6 66 4 L48 8Z', 'M48 5 C54 6 59 3 66 6 L48 8Z', 'M48 5 C53 2 60 5 65 3 L48 8Z'
    pennant = (f'<path d="{p0}" fill="{RED}" stroke="{RED}" stroke-width=".8">'
               f'<animate attributeName="d" values="{p0};{p1};{p2};{p0}" dur=".9s" repeatCount="indefinite"/></path>')
    # St Andrew's ensign of the Russian navy at the stern
    ensign = (f'<path d="M11 57 L8 44" stroke-width="1.2"/>'
              f'<g><path d="M8 44 L-1 46 L1 53 L9.6 51Z" fill="{SNOW}" stroke-width=".9"/>'
              f'<path d="M8 44 L1 53M-1 46 L9.6 51" stroke="#2C4FA0" stroke-width="1.6"/>'
              f'{rot([-4, 5, -4], 8.5, 47.5, 1.4)}</g>')
    foam = puffs(86, 77, 6, -2, 1, 3.2, 1.2, n=3, fill=SNOW, stroke=SEA, op=.9)
    ship = (f'<g>{ensign}{masts}{sl}{pennant}{hull}{foam}'
            f'{rot([-3, 3, -3], 48, 76, 3.2)}</g>')
    body = (waves(80, SEA2, 2.2, crest=False, amp=2.5)
            + f'<g>{ship}{move(["0 0", "0 1.5", "0 0"], 1.6)}</g>'
            + waves(84, SEA, 1.3))
    return svg(body, 'Фрегат под парусами')


# ---------------------------------------------------------------- paddle steamer
def steamer():
    hull = (f'<path d="M8 64 L88 64 C86 70 82 75 74 78 L22 78 C14 76 10 70 8 64Z" fill="#2A2320" stroke-width="1.4"/>'
            f'<path d="M14 58 h62 v6 h-62z" fill="{PAPER}" stroke-width="1"/>'
            + ''.join(f'<rect x="{x}" y="59.6" width="2.6" height="2.4" fill="{INK}" stroke="none"/>' for x in range(18, 74, 6)))
    paddle = (f'<g>{wheel(48, 66, 11, 1.1, n=10, rim=BROWN)}</g>'
              f'<path d="M35 66 A13 13 0 0 1 61 66Z" fill="{RED}" stroke-width="1.4"/>'
              + ''.join(f'<path d="M48 66 L{48 + 12 * __import__("math").cos(a):.1f} {66 - 12 * __import__("math").sin(a):.1f}" stroke="{GOLD}" stroke-width=".9"/>'
                        for a in [0.5, 1.0, 1.57, 2.14, 2.64]))
    masts = f'<path d="M24 58V22M72 58V20M72 20 L95 56" stroke-width="1.6"/>'
    sl = (sails(24, [(26, 12, 9), (37, 15, 12)], 2.8)
          + f'<path d="M72 24 L92 56 L74 56Z" fill="{PAPER}" stroke-width="1.2"/>')
    funnel = (f'<path d="M50 58 L50 26 L58 26 L58 58Z" fill="{INK}" stroke-width="1"/>'
              f'<path d="M50 30 h8" stroke="{RED}" stroke-width="2.4"/>')
    smoke = puffs(54, 24, -26, -16, 2.5, 8, 2.4, n=4, fill='#D8D2C4', stroke=INK, op=.8)
    ship = f'<g>{smoke}{masts}{sl}{funnel}{hull}{paddle}{rot([-2, 2, -2], 48, 76, 2.6)}</g>'
    body = (waves(80, SEA2, 2.2, crest=False, amp=2.5)
            + f'<g>{ship}{move(["0 0", "0 1.2", "0 0"], 1.3)}</g>'
            + waves(84, SEA, 1.2))
    return svg(body, 'Пароход', (0, 12, 96, 84))


# ---------------------------------------------------------------- coach (Karamzin's kibitka/diligence in summer)
def carriage():
    dur = .5
    coach = (f'<path d="M10 42 L46 42 L44 38 L12 38Z" fill="{INK}"/>'
             f'<path d="M15 38 v-5 h20 v5" fill="{BROWN}" stroke-width="1.1"/><path d="M15 35.5h20" stroke-width=".6"/>'
             f'<path d="M9 49 C9 44 12 42 16 42 L40 42 C44 42 46 45 47 49 L49 69 L7 69Z" fill="{GREEN}" stroke-width="1.5"/>'
             f'<rect x="12" y="46" width="11" height="9" rx="1" fill="{PAPER}" stroke-width="1.1"/>'
             f'<rect x="27" y="46" width="11" height="9" rx="1" fill="{PAPER}" stroke-width="1.1"/>'
             f'<path d="M25 44v24" stroke-width=".8"/><path d="M8 59H48" stroke="{GOLD}" stroke-width="1.6"/>'
             + ''.join(f'<path d="M{x} 61v6" stroke-width=".7" opacity=".7"/>' for x in range(11, 47, 3))
             + f'<path d="M7 71 L53 71" stroke-width="2"/><path d="M9 69 c-3 0 -3 3 0 3M47 69c3 0 3 3 0 3" fill="none" stroke-width="1.2"/>'
             # coachman on the box
             f'<path d="M46 52 h9 v3 h-9z" fill="{BROWN}" stroke-width="1"/>'
             f'<path d="M47 52 L48 41 C48 38 53 38 53 41 L54 52Z" fill="{RED}" stroke-width="1.1"/>'
             f'<circle cx="50.5" cy="35.5" r="3" fill="{PAPER}" stroke-width="1"/>'
             f'<path d="M47.3 33 h6.4 M48.3 33 v-5 h4.4 v5" fill="{INK}" stroke-width="1.3"/>'
             f'<path d="M52.5 44 L58 47 L90 58" fill="none" stroke-width=".7"/>'
             f'<g><path d="M53 43 C58 34 62 30 66 25" fill="none" stroke-width=".9"/>{rot([-6, 8, -6], 53, 43, dur * 2)}</g>'
             f'{rot([-1.2, 1.2, -1.2], 28, 78, dur * 1.2)}')
    body = (ticks(89.5, dur)
            + puffs(3, 85, -8, -5, 1, 4.5, 1.1, n=3, fill='#D9CDB0', stroke='#9C8B6A', op=.8)
            + f'<path d="M50 70 L80 68" stroke-width="1.8"/>'
            + horse(56, 55.5, 1.02, dur)
            + f'<g>{coach}</g>'
            + wheel(16, 78, 10, .8) + wheel(41, 80, 8, .64))
    return svg(body, 'Карета', (0, 22, 96, 70))


# ---------------------------------------------------------------- winter kibitka with a duga and bell
def sledge():
    dur = .5
    duga = (f'<path d="M24.5 17 C23 2 34 2 33 17" fill="none" stroke="{RED}" stroke-width="2.2"/>'
            f'<path d="M24.5 17 C23 2 34 2 33 17" fill="none" stroke="{GOLD}" stroke-width=".6"/>'
            f'<g><path d="M28.6 6.5 v1.6" stroke-width=".7"/><path d="M27.3 10 C27.3 7.6 30 7.6 30 10Z" fill="{GOLD}" stroke-width=".7"/>'
            f'{rot([-25, 25, -25], 28.6, 6.5, dur)}</g>')
    sled = (f'<path d="M3 84 L46 84 C52 84 55 80 52 75" fill="none" stroke-width="2.4"/>'
            f'<path d="M10 84v-6M24 84v-6M38 84v-6" stroke-width="1.4"/>'
            f'<path d="M6 78 L47 78 L45 67 L8 67Z" fill="{BROWN}" stroke-width="1.3"/>'
            + ''.join(f'<path d="M{x} 69v7" stroke-width=".6" opacity=".7"/>' for x in range(11, 45, 3))
            + f'<path d="M7 67 L7 54 C8 44 16 40 25 41 L30 41 L33 67Z" fill="#8C6A43" stroke-width="1.4"/>'
            + ''.join(f'<path d="M{9 + i * 4} 66 C{9 + i * 4} 55 {12 + i * 3} 47 {17 + i * 2} 43" fill="none" stroke-width=".6" opacity=".7"/>' for i in range(4))
            + f'<path d="M25.5 44 C29 45 31 52 32 66 L28.5 66 C27.5 56 26.5 50 24 45Z" fill="{INK}"/>'
            f'<circle cx="28.6" cy="52" r="2" fill="{PAPER}" stroke-width=".7"/>'
            # yamshchik in a red coat and fur hat
            f'<path d="M37 67 L37.5 56 C38 53 44 53 44.5 56 L46 67Z" fill="{RED}" stroke-width="1.1"/>'
            f'<circle cx="41" cy="50.5" r="3" fill="{PAPER}" stroke-width="1"/>'
            f'<path d="M37.6 49.3 C37.6 44.5 44.4 44.5 44.4 49.3Z" fill="{INK}"/>'
            f'<path d="M44 58 L58 60 L91 59" fill="none" stroke-width=".7"/>'
            f'{rot([-1.4, 1.4, -1.4], 28, 84, dur * 1.6)}')
    snow = (f'<path d="M-4 90 C12 86 30 87 48 89 S84 86 100 89 V96 H-4Z" fill="{SNOW}" stroke="{SNOWSH}" stroke-width="1.2"/>'
            + ticks(91, dur, color=SNOWSH, width=1.4, op=.9))
    body = (snow
            + puffs(4, 84, -9, -6, 1.2, 4.5, 1, n=3, fill=SNOW, stroke=SNOWSH, op=.95)
            + f'<path d="M46 75 L82 70" stroke-width="1.8"/>'
            + horse(56, 55.5, 1.02, dur, extra=duga, color='#7A5A3A')
            + f'<g>{sled}</g>')
    return svg(body, 'Кибитка на санях', (0, 36, 96, 58))


# ---------------------------------------------------------------- rider
def rider():
    dur = .46
    man = (f'<g><path d="M17 -2 C12 0 9 4 6.5 7 L16 6Z" fill="{RED}" stroke-width=".8">'
           f'</path>{rot([-6, 8, -6], 17, -2, dur)}</g>'
           f'<path d="M16 8 L17 -2 C18 -5 22 -5 23 -2 L23.5 8Z" fill="{GREEN}" stroke-width=".9"/>'
           f'<path d="M20 8 L22.5 13.5 L20.5 18.5 h1.8" fill="none" stroke="{INK}" stroke-width="1.8"/>'
           f'<circle cx="20.5" cy="-7" r="2.6" fill="{PAPER}" stroke-width=".8"/>'
           f'<path d="M16.6 -8.4 C17.6 -12.6 23.4 -12.6 24.4 -8.4Z" fill="{INK}" stroke-width=".6"/>'
           f'<path d="M22 -1 L27 3.5 L35.5 4.5" fill="none" stroke-width=".9"/>'
           f'<path d="M15 7.6 h9" stroke="{RED}" stroke-width="1.4"/>')
    body = (ticks(89.5, dur)
            + puffs(10, 85, -8, -5, 1, 4.5, 1, n=3, fill='#D9CDB0', stroke='#9C8B6A', op=.8)
            + horse(22, 37, 1.6, dur, extra=man))
    return svg(body, 'Верхом', (0, 14, 96, 80))


# ---------------------------------------------------------------- walker in a town
def walker():
    dur = 1.0

    def leg(hx, a, b, far):
        c = '#6E6A60' if far else GREY
        return (f'<g><path d="M{hx} 57 L{hx + 1} 71 L{hx} 84.5" fill="none" stroke="{c}" stroke-width="4.6"/>'
                f'<path d="M{hx - 1} 85.5 h5.5" stroke="{INK}" stroke-width="2.6"/>{rot([a, b, a], hx, 57, dur)}</g>')
    arm_back = (f'<g><path d="M47 35 L45.5 46 L46 53" fill="none" stroke="#2E3752" stroke-width="4"/>'
                f'<rect x="42.5" y="49" width="7" height="9" rx="1" fill="{RED}" stroke-width="1"/>'
                f'{rot([18, -14, 18], 47, 35, dur)}</g>')
    arm_front = (f'<g><path d="M49 35 L51 46 L52.5 54" fill="none" stroke="{NAVY}" stroke-width="4"/>'
                 f'<path d="M53 53 L57 86" stroke="{BROWN}" stroke-width="1.8"/><circle cx="53" cy="52.5" r="1.4" fill="{GOLD}" stroke-width=".6"/>'
                 f'{rot([-16, 14, -16], 49, 35, dur)}</g>')
    tails = f'<g><path d="M42 50 L37 67 L45 63Z" fill="{NAVY}" stroke-width="1.1"/>{rot([-4, 6, -4, 6, -4], 42, 50, dur)}</g>'
    man = (leg(46, -22, 20, True) + arm_back + tails
           + f'<path d="M41.5 33 C41.5 30.5 54.5 30.5 54.5 33 L56.5 58 L39.5 58Z" fill="{NAVY}" stroke-width="1.3"/>'
           f'<path d="M48 33 L50 46" stroke-width=".7"/><circle cx="51.5" cy="41" r=".8" fill="{GOLD}" stroke="none"/><circle cx="52" cy="47" r=".8" fill="{GOLD}" stroke="none"/>'
           + leg(50, 20, -22, False)
           + f'<path d="M44.5 31 L51.5 31 L50 34 L46 34Z" fill="{SNOW}" stroke-width=".9"/>'
           f'<circle cx="48.5" cy="25.5" r="5.6" fill="{PAPER}" stroke-width="1.2"/>'
           f'<path d="M44 26 c0 3 1 4 2 4.5" fill="none" stroke-width="1.4"/><circle cx="51.6" cy="24.6" r=".8" fill="{INK}" stroke="none"/>'
           f'<path d="M40.5 20.5 h16" stroke-width="2.6"/><path d="M42.5 20 L43.4 7 H53.6 L54.5 20Z" fill="{INK}"/>'
           f'<path d="M43 17.5 h11" stroke="{RED}" stroke-width="1.2"/>'
           + arm_front)
    cobbles = ''.join(f'<path d="M{x} 89.5 h6" />' for x in range(-16, 112, 9))
    ground = (f'<g stroke="{INK}" stroke-width="1.2" opacity=".55"><g>{cobbles}{move(["0 0", "-9 0"], dur / 2, linear=True)}</g></g>')
    body = ground + f'<g>{man}{move(["0 0", "0 -1.6", "0 0", "0 -1.6", "0 0"], dur)}</g>'
    return svg(body, 'Пешком по городу', (26, 2, 44, 90))


# ---------------------------------------------------------------- early railway train
def train():
    dur = .7
    rod_path = 'M0 -5 A5 5 0 0 1 5 0 A5 5 0 0 1 0 5 A5 5 0 0 1 -5 0 A5 5 0 0 1 0 -5'
    loco = (f'<path d="M42 44 h12 v26 h-12z" fill="{RED}" stroke-width="1.3"/><path d="M40 43 h16" stroke-width="2.4"/>'
            f'<rect x="44.5" y="47" width="7" height="7" fill="{PAPER}" stroke-width=".9"/>'
            f'<path d="M54 56 h28 a4 7 0 0 1 0 14 h-28z" fill="{GREEN}" stroke-width="1.3"/>'
            f'<path d="M62 56v14M71 56v14" stroke="{GOLD}" stroke-width="1.6"/>'
            f'<path d="M64 56 v-5 a3 3 0 0 1 6 0 v5" fill="{GOLD}" stroke-width="1"/>'
            f'<path d="M76 56 L76 36 L73.5 31 L83.5 31 L81 36 L81 56Z" fill="{INK}" stroke-width="1"/>'
            f'<path d="M84 72 L92 82 L84 82Z" fill="{INK}"/><path d="M40 72 H86" stroke-width="2.2"/>')
    wheels = wheel(52, 77, 9, dur) + wheel(70, 77, 9, dur) + wheel(84, 80, 6, dur * .66)
    rod = (f'<g><path d="M52 77 H70" stroke="{GOLD}" stroke-width="2.2"/><circle cx="52" cy="77" r="1.3" fill="{INK}"/><circle cx="70" cy="77" r="1.3" fill="{INK}"/>'
           f'<animateMotion path="{rod_path}" dur="{dur}s" repeatCount="indefinite"/></g>')
    coach = (f'<path d="M4 50 C4 47 6 46 9 46 H33 C36 46 38 47 38 50 V71 H4Z" fill="{GOLD}" stroke-width="1.3"/>'
             f'<path d="M4 46 h34 l-2 -4 h-30z" fill="{INK}"/>'
             f'<rect x="8" y="50" width="9" height="8" rx="1" fill="{PAPER}" stroke-width=".9"/>'
             f'<rect x="25" y="50" width="9" height="8" rx="1" fill="{PAPER}" stroke-width=".9"/>'
             f'<path d="M21 48v21" stroke-width=".8"/><path d="M4 63 H38" stroke="{INK}" stroke-width=".8"/>'
             f'<path d="M38 70 H42" stroke-width="1.6"/>'
             f'{rot([-.8, .8, -.8], 21, 80, dur)}')
    rails = (f'<path d="M-4 86.5 H100" stroke-width="1.8"/>' + ticks(89, dur / 2, step=8, length=5, width=2, op=.6))
    smoke = puffs(78.5, 28, -34, -14, 2.5, 8.5, 2, n=4, fill='#E2DCCF', stroke=INK, op=.85)
    body = (rails + smoke + f'<g>{coach}</g>' + wheel(12, 80, 6, dur * .66) + wheel(30, 80, 6, dur * .66)
            + f'<g>{loco}{move(["0 0", "0 -.6", "0 0"], dur / 2)}</g>' + wheels + rod)
    return svg(body, 'Поезд', (0, 18, 96, 74))


# ================================================================ views toward the reader (-s, going south)
# and away from the reader (-n, going north). Symmetric around x=48, so no flip is needed.

def animd(vals, dur, begin=0):
    return (f'<animate attributeName="d" values="{";".join(vals + [vals[0]])}" dur="{dur}s" begin="{begin}s" '
            f'repeatCount="indefinite" calcMode="spline" keySplines="{spl(len(vals) + 1)}"/>')


def edge_wheel(cx, cy, rx, ry, dur):
    """A wheel seen edge-on: the tread pattern runs round, so it looks turning."""
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{PAPER}" fill-opacity=".6" stroke-width="2.2"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx * .55:.2f}" ry="{ry - 1.4}" fill="none" stroke-width="1.1" stroke-dasharray="2.2 2.6">'
            f'<animate attributeName="stroke-dashoffset" from="0" to="-9.6" dur="{dur}s" repeatCount="indefinite"/></ellipse>')


def horse_front(x, y, s, dur, extra='', color=BROWN):
    """A horse coming at the reader; local coords centred on 0, ground at 0, top at about -51."""
    def leg(hx, up_first, far=False):
        c = '#3A2A1C' if far else color
        st_, lift = f'M{hx} -18 L{hx} -9 L{hx} 0', f'M{hx} -18 L{hx + (1.5 if hx > 0 else -1.5)} -11 L{hx} -6'
        vals = [lift, st_] if up_first else [st_, lift]
        return (f'<path d="{vals[0]}" fill="none" stroke="{c}" stroke-width="{3 if far else 3.4}">{animd(vals, dur / 2 * 2)}</path>')
    body = (leg(-8, False, True) + leg(8, True, True)
            + f'<ellipse cx="0" cy="-20" rx="10" ry="8" fill="{color}" stroke-width="1.2"/>'
            + leg(-4.5, True) + leg(4.5, False)
            + f'<path d="M-6 -24 L-5 -33 L5 -33 L6 -24Z" fill="{color}" stroke-width="1.1"/>'
            f'<ellipse cx="0" cy="-37" rx="5.6" ry="10" fill="{color}" stroke-width="1.2"/>'
            f'<path d="M-5 -45 L-7.5 -52 L-2 -46.5Z M5 -45 L7.5 -52 L2 -46.5Z" fill="{color}" stroke-width="1"/>'
            f'<path d="M0 -45 L0 -32" stroke="{PAPER}" stroke-width="1.6"/>'
            f'<ellipse cx="0" cy="-29.5" rx="4.6" ry="3.4" fill="#3A2A1C" stroke-width=".9"/>'
            f'<circle cx="-1.6" cy="-29" r=".7" fill="{INK}" stroke="none"/><circle cx="1.6" cy="-29" r=".7" fill="{INK}" stroke="none"/>'
            f'<circle cx="-4.2" cy="-40" r="1" fill="{PAPER}" stroke-width=".5"/><circle cx="4.2" cy="-40" r="1" fill="{PAPER}" stroke-width=".5"/>'
            f'<path d="M-2.5 -46 C-1 -42 1 -42 2.5 -46" fill="{INK}" stroke-width=".8"/>'
            f'<path d="M-6 -24 C-2 -21 2 -21 6 -24" fill="none" stroke="{RED}" stroke-width="1.6"/>')
    bob = move(['0 0', '0 -1.2', '0 0', '0 -1.2', '0 0'], dur)
    return f'<g transform="translate({x} {y}) scale({s})"><g>{body}{extra}{bob}</g></g>'


def horse_back(x, y, s, dur, extra='', color=BROWN):
    """A horse going away from the reader: rump, swishing tail, hind legs, ears beyond."""
    def leg(hx, up_first):
        st_, lift = f'M{hx} -20 L{hx} -10 L{hx} 0', f'M{hx} -20 L{hx} -13 L{hx + (2 if hx > 0 else -2)} -6'
        vals = [lift, st_] if up_first else [st_, lift]
        return f'<path d="{vals[0]}" fill="none" stroke="{color}" stroke-width="3.6">{animd(vals, dur)}</path>'
    body = (f'<path d="M-4 -30 L-3.5 -46 L3.5 -46 L4 -30Z" fill="{color}" stroke-width="1.1"/>'
            f'<path d="M-3.5 -46 L-5 -51 L-1.5 -47Z M3.5 -46 L5 -51 L1.5 -47Z" fill="{color}" stroke-width="1"/>'
            f'<path d="M-1.5 -46 L-1 -32 L1 -32 L1.5 -46" fill="{INK}" stroke-width=".6"/>'
            + leg(-5.5, True) + leg(5.5, False)
            + f'<ellipse cx="-5" cy="-25" rx="7" ry="8.5" fill="{color}" stroke-width="1.2"/>'
            f'<ellipse cx="5" cy="-25" rx="7" ry="8.5" fill="{color}" stroke-width="1.2"/>'
            f'<path d="M0 -31 C-1 -26 -1 -22 0 -18" fill="none" stroke-width=".9"/>'
            f'<g><path d="M0 -32 C-2 -26 -3 -18 -1 -10 C1 -14 2 -24 1 -32Z" fill="{INK}" stroke-width=".6"/>{rot([-14, 14, -14], 0, -32, dur * 2)}</g>')
    bob = move(['0 0', '0 -1.2', '0 0', '0 -1.2', '0 0'], dur)
    return f'<g transform="translate({x} {y}) scale({s})"><g>{body}{extra}{bob}</g></g>'


def sail_f(y, w, h, b):
    l, r = 48 - w / 2, 48 + w / 2
    return f'M{l} {y}L{r} {y}L{r - 1.5} {y + h}Q48 {y + h + b} {l + 1.5} {y + h}Z'


def frigate_s():
    specs = [(5, 18, 8), (15, 26, 10), (27, 34, 12), (41, 42, 12)]
    sl = ''
    for i, (y, w, h) in enumerate(specs):
        d0, d1 = sail_f(y, w, h, 3.5), sail_f(y, w, h, 6)
        sl += (f'<path d="{d0}" fill="{PAPER}" stroke-width="1.3">{animd([d0, d1], 2.6, -.2 * i)}</path>'
               + ''.join(f'<path d="M{48 + k * w / 6:.1f} {y + 1.5}V{y + h - .5}" stroke-width=".5" opacity=".55"/>' for k in (-2, -1, 1, 2))
               + f'<path d="M{48 - w / 2 - 1.5} {y}h{w + 3}" stroke-width="1.8"/>')
    hull = (f'<path d="M30 60 L66 60 L61 73 Q48 83 35 73Z" fill="#2A2320" stroke-width="1.4"/>'
            f'<path d="M31.5 63.5 L64.5 63.5 L63.3 67 L32.7 67Z" fill="{PAPER}" stroke-width=".7"/>'
            + ''.join(f'<rect x="{x}" y="64.3" width="2.4" height="2" fill="{INK}" stroke="none"/>' for x in (35, 40, 54.5, 59.5))
            + f'<path d="M48 61 L46 72 L48 76 L50 72Z" fill="{GOLD}" stroke-width=".8"/>'
            f'<path d="M33 61 v5 m-2 -2 h4 M63 61 v5 m-2 -2 h4" stroke-width="1"/>')
    mast = f'<path d="M48 61V1" stroke-width="2.2"/>'
    p0, p1 = 'M48 1 C52 0 55 3 60 1 L48 4Z', 'M48 1 C52 3 56 0 60 3 L48 4Z'
    pennant = f'<path d="{p0}" fill="{RED}" stroke="{RED}" stroke-width=".8">{animd([p0, p1], .8)}</path>'
    foam = (puffs(37, 79, -10, 1, 1, 3.5, 1.2, n=3, fill=SNOW, stroke=SEA, op=.95)
            + puffs(59, 79, 10, 1, 1, 3.5, 1.2, n=3, fill=SNOW, stroke=SEA, op=.95))
    ship = f'<g>{mast}{sl}{pennant}{hull}{foam}{rot([-4, 4, -4], 48, 80, 3.2)}</g>'
    body = (waves(80, SEA2, 2.6, crest=False, amp=2)
            + f'<g>{ship}{move(["0 0", "0 1.8", "0 0"], 1.6)}</g>' + waves(85, SEA, 1.8))
    return svg(body, 'Фрегат идёт на зрителя')


def frigate_n():
    specs = [(5, 18, 8), (15, 26, 10), (27, 34, 12), (41, 40, 11)]
    sl = ''
    for i, (y, w, h) in enumerate(specs):
        d0, d1 = sail_f(y, w, h, -2.5), sail_f(y, w, h, -4.5)
        sl += (f'<path d="{d0}" fill="#E4DAC0" stroke-width="1.3">{animd([d0, d1], 2.6, -.2 * i)}</path>'
               + ''.join(f'<path d="M{48 + k * w / 7:.1f} {y + 1.5}V{y + h - 2.5}" stroke-width=".5" opacity=".6"/>' for k in (-3, -2, -1, 1, 2, 3))
               + f'<path d="M{48 - w / 2 - 1.5} {y}h{w + 3}" stroke-width="1.8"/>')
    hull = (f'<path d="M27 54 L69 54 L66 70 Q48 79 30 70Z" fill="#2A2320" stroke-width="1.4"/>'
            f'<path d="M28 57.5 H68" stroke="{GOLD}" stroke-width="1.2"/>'
            + ''.join(f'<rect x="{x}" y="59" width="4" height="4" fill="#F2D38A" stroke-width=".6"/>' for x in range(32, 64, 6))
            + ''.join(f'<rect x="{x}" y="65" width="3" height="2.6" fill="#F2D38A" stroke-width=".5"/>' for x in range(37, 60, 6))
            + f'<circle cx="28" cy="52" r="1.8" fill="{GOLD}" stroke-width=".7"/><circle cx="68" cy="52" r="1.8" fill="{GOLD}" stroke-width=".7"/>')
    ensign = (f'<path d="M48 54 V43" stroke-width="1.2"/>'
              f'<g><path d="M48 43 L58 44.5 L57 51 L48 50Z" fill="{SNOW}" stroke-width=".9"/>'
              f'<path d="M48 43 L57 51M58 44.5 L48 50" stroke="#2C4FA0" stroke-width="1.5"/>{rot([-6, 5, -6], 48, 46.5, 1.4)}</g>')
    mast = f'<path d="M48 54V1" stroke-width="2.2"/>'
    p0, p1 = 'M48 1 C44 0 41 3 36 1 L48 4Z', 'M48 1 C44 3 40 0 36 3 L48 4Z'
    pennant = f'<path d="{p0}" fill="{RED}" stroke="{RED}" stroke-width=".8">{animd([p0, p1], .8)}</path>'
    wake = (f'<g stroke="{SNOW}" stroke-width="1.6" fill="none">'
            f'<path d="M40 79 L30 95M56 79 L66 95"/><path d="M44 82 L41 95M52 82 L55 95" stroke-dasharray="3 3">'
            f'<animate attributeName="stroke-dashoffset" from="0" to="-6" dur=".6s" repeatCount="indefinite"/></path></g>')
    ship = f'<g>{mast}{sl}{pennant}{hull}{ensign}{rot([-4, 4, -4], 48, 78, 3.2)}</g>'
    body = (waves(78, SEA2, 2.6, crest=False, amp=2)
            + f'<g>{ship}{move(["0 0", "0 1.6", "0 0"], 1.6)}</g>' + waves(83, SEA, 1.8) + wake)
    return svg(body, 'Фрегат уходит от зрителя')


def coachman(x, y, dur, back=False):
    whip = f'<g><path d="M{x + 3} {y + 8} C{x + 8} {y - 2} {x + 12} {y - 8} {x + 18} {y - 14}" fill="none" stroke-width=".9"/>{rot([-6, 8, -6], x + 3, y + 8, dur * 2)}</g>'
    face = (f'<circle cx="{x}" cy="{y}" r="3.2" fill="{PAPER}" stroke-width="1"/>'
            + ('' if back else f'<circle cx="{x - 1.1}" cy="{y - .3}" r=".45" fill="{INK}" stroke="none"/><circle cx="{x + 1.1}" cy="{y - .3}" r=".45" fill="{INK}" stroke="none"/>')
            + (f'<path d="M{x - 3.2} {y + .5} C{x - 2} {y + 3.2} {x + 2} {y + 3.2} {x + 3.2} {y + .5}" fill="{INK}" stroke-width=".5"/>' if back else ''))
    return (f'<path d="M{x - 4.5} {y + 15} L{x - 4} {y + 5} C{x - 3} {y + 2.5} {x + 3} {y + 2.5} {x + 4} {y + 5} L{x + 4.5} {y + 15}Z" fill="{RED}" stroke-width="1.1"/>'
            + face + f'<path d="M{x - 3.4} {y - 2.6} h6.8 M{x - 2.3} {y - 2.6} v-5 h4.6 v5" fill="{INK}" stroke-width="1.3"/>' + whip)


def carriage_s():
    dur = .5
    coach = (f'<path d="M34 21 v-5 h28 v5" fill="{BROWN}" stroke-width="1.1"/>'
             f'<path d="M28 25 L68 25 L66 21 L30 21Z" fill="{INK}"/>'
             f'<path d="M27 25 H69 L71 64 H25Z" fill="{GREEN}" stroke-width="1.5"/>'
             f'<rect x="33" y="29" width="30" height="15" rx="1.5" fill="#2A2320" stroke-width="1.1"/>'
             f'<circle cx="43" cy="37" r="3.6" fill="{PAPER}" stroke-width=".8"/><path d="M39.5 34.5 C40 30.5 46 30.5 46.5 34.5Z" fill="{INK}" stroke-width=".6"/>'
             f'<path d="M26 51H70" stroke="{GOLD}" stroke-width="1.6"/>'
             + ''.join(f'<path d="M{x} 54v8" stroke-width=".6" opacity=".7"/>' for x in range(29, 69, 3))
             + f'<rect x="22.5" y="36" width="3.5" height="6" fill="{GOLD}" stroke-width=".8"/><rect x="70" y="36" width="3.5" height="6" fill="{GOLD}" stroke-width=".8"/>'
             f'<path d="M23 70 H73" stroke-width="2"/>'
             + coachman(60, 40, dur)
             + f'{rot([-1.4, 1.4, -1.4], 48, 86, dur * 1.2)}')
    body = (f'<ellipse cx="48" cy="88" rx="28" ry="2.6" fill="{INK}" opacity=".18" stroke="none"/>'
            + puffs(20, 86, -8, -3, 1, 4, 1.1, n=3, fill='#D9CDB0', stroke='#9C8B6A', op=.8)
            + puffs(76, 86, 8, -3, 1, 4, 1.1, n=3, fill='#D9CDB0', stroke='#9C8B6A', op=.8)
            + f'<g>{coach}</g>' + edge_wheel(23, 75, 3.2, 12.5, .5) + edge_wheel(73, 75, 3.2, 12.5, .5)
            + f'<path d="M40 66 L42 72 M56 66 L54 72" stroke-width="1.6"/>'
            + horse_front(48, 88, 1.0, dur))
    return svg(body, 'Карета едет на зрителя', (8, 2, 80, 90))


def carriage_n():
    dur = .5
    coach = (coachman(60, 13, dur, back=True)
             + f'<path d="M34 23 v-5 h28 v5" fill="{BROWN}" stroke-width="1.1"/>'
             f'<path d="M27 27 L69 27 L67 23 L29 23Z" fill="{INK}"/>'
             f'<path d="M26 27 H70 L72 66 H24Z" fill="{GREEN}" stroke-width="1.5"/>'
             f'<rect x="40" y="31" width="16" height="9" rx="1.5" fill="{PAPER}" stroke-width="1"/>'
             f'<path d="M25 45H71" stroke="{GOLD}" stroke-width="1.6"/>'
             f'<path d="M30 49 H66 V64 H30Z" fill="{BROWN}" stroke-width="1.2"/>'
             f'<path d="M36 49v15M60 49v15" stroke="{INK}" stroke-width="1.6"/><path d="M30 56 H66" stroke-width=".6" opacity=".7"/>'
             f'<path d="M23 71 H73" stroke-width="2"/>'
             f'{rot([-1.4, 1.4, -1.4], 48, 86, dur * 1.2)}')
    body = (f'<ellipse cx="48" cy="88" rx="28" ry="2.6" fill="{INK}" opacity=".18" stroke="none"/>'
            + f'<g>{coach}</g>' + edge_wheel(22, 75, 3.4, 13, .5) + edge_wheel(74, 75, 3.4, 13, .5)
            + puffs(40, 86, -6, 6, 1.5, 5, 1.1, n=3, fill='#D9CDB0', stroke='#9C8B6A', op=.85)
            + puffs(56, 86, 6, 6, 1.5, 5, 1.1, n=3, fill='#D9CDB0', stroke='#9C8B6A', op=.85))
    return svg(body, 'Карета уезжает от зрителя', (8, 2, 80, 94))


def duga_front(dur):
    return (f'<path d="M-12 -21 C-13 -60 13 -60 12 -21" fill="none" stroke="{RED}" stroke-width="2.6"/>'
            f'<path d="M-12 -21 C-13 -60 13 -60 12 -21" fill="none" stroke="{GOLD}" stroke-width=".7"/>'
            f'<g><path d="M0 -50 v2" stroke-width=".7"/><path d="M-2 -44.5 C-2 -48.5 2 -48.5 2 -44.5Z" fill="{GOLD}" stroke-width=".7"/>'
            f'{rot([-25, 25, -25], 0, -50, dur)}</g>')


def snow_ground(y=88):
    return (f'<path d="M10 {y + 1} C30 {y - 3} 66 {y - 3} 86 {y + 1} V96 H10Z" fill="{SNOW}" stroke="{SNOWSH}" stroke-width="1.2"/>')


def sledge_s():
    dur = .5
    sled = (f'<path d="M23 66 L23 42 C23 24 73 24 73 42 L73 66Z" fill="#8C6A43" stroke-width="1.4"/>'
            + ''.join(f'<path d="M{27 + i * 4.2:.1f} 64 L{27 + i * 4.2:.1f} 44" stroke-width=".6" opacity=".6"/>' for i in range(11))
            + f'<path d="M31 66 L31 45 C31 33 65 33 65 45 L65 66Z" fill="#2A2320" stroke-width="1.1"/>'
            f'<circle cx="44" cy="48" r="4" fill="{PAPER}" stroke-width=".8"/><path d="M40 46.5 C40 41 48 41 48 46.5Z" fill="{INK}"/>'
            f'<path d="M21 64 H75 L73 77 H23Z" fill="{BROWN}" stroke-width="1.3"/>'
            + ''.join(f'<path d="M{x} 66v9" stroke-width=".6" opacity=".7"/>' for x in range(26, 72, 3))
            + coachman(61, 50, dur).replace(f'fill="{INK}" stroke-width="1.3"/>', f'fill="{INK}" stroke-width="1.3"/>', 1)
            + f'{rot([-1.6, 1.6, -1.6], 48, 86, dur * 1.6)}')
    runners = (f'<path d="M27 74 V85 C27 89 32 89 31 84" fill="none" stroke-width="2.2"/>'
               f'<path d="M69 74 V85 C69 89 64 89 65 84" fill="none" stroke-width="2.2"/>')
    body = (snow_ground()
            + puffs(22, 86, -9, -4, 1.2, 4.5, 1, n=3, fill=SNOW, stroke=SNOWSH, op=.95)
            + puffs(74, 86, 9, -4, 1.2, 4.5, 1, n=3, fill=SNOW, stroke=SNOWSH, op=.95)
            + f'<g>{sled}</g>' + runners
            + f'<path d="M34 72 L40 68 M62 72 L56 68" stroke-width="1.6"/>'
            + horse_front(48, 89, 1.0, dur, extra=duga_front(dur), color='#7A5A3A'))
    return svg(body, 'Кибитка едет на зрителя', (8, 2, 80, 94))


def sledge_n():
    dur = .5
    duga = (f'<g><path d="M38 30 C37 10 59 10 58 30" fill="none" stroke="{RED}" stroke-width="2.4"/>'
            f'<path d="M38 30 C37 10 59 10 58 30" fill="none" stroke="{GOLD}" stroke-width=".6"/>'
            f'<g><path d="M48 15 v2" stroke-width=".7"/><path d="M46.2 20.2 C46.2 16.8 49.8 16.8 49.8 20.2Z" fill="{GOLD}" stroke-width=".7"/>{rot([-25, 25, -25], 48, 15, dur)}</g>'
            f'{move(["0 0", "0 -1", "0 0", "0 -1", "0 0"], dur)}</g>')
    sled = (f'<path d="M22 68 L22 42 C22 22 74 22 74 42 L74 68Z" fill="#8C6A43" stroke-width="1.4"/>'
            + ''.join(f'<path d="M{26 + i * 4.4:.1f} 66 C{26 + i * 4.4:.1f} 50 {30 + i * 3.6:.1f} 38 48 29" fill="none" stroke-width=".6" opacity=".55"/>' for i in range(5))
            + ''.join(f'<path d="M{70 - i * 4.4:.1f} 66 C{70 - i * 4.4:.1f} 50 {66 - i * 3.6:.1f} 38 48 29" fill="none" stroke-width=".6" opacity=".55"/>' for i in range(5))
            + f'<path d="M32 52 H64 V64 H32Z" fill="{BROWN}" stroke-width="1.2"/><path d="M32 58 H64 M40 52v12 M56 52v12" stroke-width="1.1"/>'
            f'<path d="M20 66 H76 L74 78 H22Z" fill="{BROWN}" stroke-width="1.3"/>'
            + ''.join(f'<path d="M{x} 68v8" stroke-width=".6" opacity=".7"/>' for x in range(25, 73, 3))
            + f'{rot([-1.6, 1.6, -1.6], 48, 86, dur * 1.6)}')
    runners = (f'<path d="M26 76 V87" stroke-width="2.2"/><path d="M70 76 V87" stroke-width="2.2"/>'
               f'<path d="M26 88 L20 96 M70 88 L76 96" stroke="{SNOWSH}" stroke-width="2"/>')
    body = (snow_ground() + duga + f'<g>{sled}</g>' + runners
            + puffs(36, 88, -5, 5, 1.2, 4.5, 1, n=3, fill=SNOW, stroke=SNOWSH, op=.95)
            + puffs(60, 88, 5, 5, 1.2, 4.5, 1, n=3, fill=SNOW, stroke=SNOWSH, op=.95))
    return svg(body, 'Кибитка уезжает от зрителя', (8, 4, 80, 92))


def rider_s():
    dur = .46
    bob = move(['0 0', '0 -1.3', '0 0', '0 -1.3', '0 0'], dur)
    man = (f'<g><path d="M41 22 C35 26 33 32 32 38 L41 36Z M55 22 C61 26 63 32 64 38 L55 36Z" fill="{RED}" stroke-width=".8"/>{rot([-3, 3, -3], 48, 22, dur)}</g>'
           f'<path d="M40 38 L41 24 C42 20 54 20 55 24 L56 38Z" fill="{GREEN}" stroke-width="1"/>'
           f'<path d="M46 24 L48 30 L50 24" fill="{SNOW}" stroke-width=".7"/>'
           f'<path d="M40 37 L36.5 55 h-2 M56 37 L59.5 55 h2" fill="none" stroke-width="2.6"/>'
           f'<path d="M42 27 L45 41 M54 27 L51 41" fill="none" stroke="{GREEN}" stroke-width="2.4"/>'
           f'<circle cx="48" cy="15.5" r="4.4" fill="{PAPER}" stroke-width="1"/>'
           f'<circle cx="46.4" cy="15.3" r=".55" fill="{INK}" stroke="none"/><circle cx="49.6" cy="15.3" r=".55" fill="{INK}" stroke="none"/>'
           f'<path d="M40.5 12.5 C42 5 54 5 55.5 12.5Z" fill="{INK}" stroke-width=".7"/><circle cx="48" cy="8.5" r="1" fill="{RED}" stroke="none"/>')
    body = (f'<ellipse cx="48" cy="89" rx="16" ry="2.2" fill="{INK}" opacity=".18" stroke="none"/>'
            + puffs(38, 87, -8, -3, 1, 4, 1, n=3, fill='#D9CDB0', stroke='#9C8B6A', op=.8)
            + puffs(58, 87, 8, -3, 1, 4, 1, n=3, fill='#D9CDB0', stroke='#9C8B6A', op=.8)
            + f'<g>{man}{bob}</g>' + horse_front(48, 89, 1.1, dur))
    return svg(body, 'Всадник едет на зрителя', (22, 2, 52, 90))


def rider_n():
    dur = .46
    bob = move(['0 0', '0 -1.3', '0 0', '0 -1.3', '0 0'], dur)
    man = (f'<path d="M39 48 L35.5 62 h-2 M57 48 L60.5 62 h2" fill="none" stroke-width="2.6"/>'
           f'<path d="M40 50 L41 32 C42 28 54 28 55 32 L56 50Z" fill="{GREEN}" stroke-width="1"/>'
           f'<g><path d="M41 31 C37 40 36 48 37 55 L59 55 C60 48 59 40 55 31Z" fill="{RED}" stroke-width=".9"/>'
           f'<path d="M44 34 C43 42 43 48 44 54 M52 34 C53 42 53 48 52 54" fill="none" stroke-width=".6" opacity=".6"/>'
           f'{rot([-3, 3, -3], 48, 31, dur)}</g>'
           f'<circle cx="48" cy="24" r="4.4" fill="{PAPER}" stroke-width="1"/>'
           f'<path d="M43.6 24.5 C44.5 28 51.5 28 52.4 24.5 C52 22 44 22 43.6 24.5Z" fill="{INK}" stroke-width=".5"/>'
           f'<path d="M40.5 21 C42 13.5 54 13.5 55.5 21Z" fill="{INK}" stroke-width=".7"/>')
    body = (f'<ellipse cx="48" cy="89" rx="16" ry="2.2" fill="{INK}" opacity=".18" stroke="none"/>'
            + horse_back(48, 89, 1.1, dur) + f'<g>{man}{bob}</g>'
            + puffs(42, 88, -4, 5, 1, 4, 1, n=3, fill='#D9CDB0', stroke='#9C8B6A', op=.8)
            + puffs(54, 88, 4, 5, 1, 4, 1, n=3, fill='#D9CDB0', stroke='#9C8B6A', op=.8))
    return svg(body, 'Всадник уезжает от зрителя', (22, 10, 52, 86))


def walker_fb(back):
    dur = 1.0

    def leg(hx, up_first):
        o = -1 if hx < 48 else 1
        st_, lift = f'M{hx} 58 L{hx} 72 L{hx} 85', f'M{hx} 58 L{hx + o} 68 L{hx} 80'
        vals = [lift, st_] if up_first else [st_, lift]
        s0, s1 = f'M{hx - 2.8} 86 h5.6', f'M{hx - 2.8} 81.5 h5.6'
        sv = [s1, s0] if up_first else [s0, s1]
        return (f'<path d="{vals[0]}" fill="none" stroke="{GREY}" stroke-width="4.8">{animd(vals, dur)}</path>'
                f'<path d="{sv[0]}" stroke="{INK}" stroke-width="2.8">{animd(sv, dur)}</path>')
    arm_l = (f'<g><path d="M41 35 L39 46 L39.5 53" fill="none" stroke="{NAVY}" stroke-width="4"/>'
             + (f'<rect x="35" y="47" width="7" height="9" rx="1" fill="{RED}" stroke-width="1"/>')
             + f'{rot([6, -6, 6], 41, 35, dur)}</g>')
    arm_r = (f'<g><path d="M55 35 L57 46 L57.5 53" fill="none" stroke="{NAVY}" stroke-width="4"/>'
             f'<path d="M57.5 52 L61 86" stroke="{BROWN}" stroke-width="1.8"/><circle cx="57.6" cy="52" r="1.4" fill="{GOLD}" stroke-width=".6"/>'
             f'{rot([-6, 6, -6], 55, 35, dur)}</g>')
    coat = f'<path d="M40.5 33 C40.5 30.5 55.5 30.5 55.5 33 L58 61 L38 61Z" fill="{NAVY}" stroke-width="1.3"/>'
    if back:
        detail = (f'<path d="M48 44 V61" stroke-width=".9"/><circle cx="46" cy="45" r=".8" fill="{GOLD}" stroke="none"/><circle cx="50" cy="45" r=".8" fill="{GOLD}" stroke="none"/>'
                  f'<path d="M44 31.5 H52 L51.5 33.5 H44.5Z" fill="{NAVY}" stroke-width=".8"/>'
                  f'<circle cx="48" cy="25.5" r="5.6" fill="{PAPER}" stroke-width="1.2"/>'
                  f'<path d="M42.4 25 C42.6 30 53.4 30 53.6 25 C53 21 43 21 42.4 25Z" fill="#4A3426" stroke-width=".6"/>')
    else:
        detail = (f'<path d="M45 32 L51 32 L50.5 50 L45.5 50Z" fill="{GOLD}" stroke-width=".8"/>'
                  + ''.join(f'<circle cx="48" cy="{y}" r=".7" fill="{INK}" stroke="none"/>' for y in (38, 42, 46))
                  + f'<path d="M44.5 31 L51.5 31 L50 34.5 L46 34.5Z" fill="{SNOW}" stroke-width=".9"/>'
                  f'<circle cx="48" cy="25.5" r="5.6" fill="{PAPER}" stroke-width="1.2"/>'
                  f'<path d="M42.6 24 c0 3 .6 4.5 1.6 5.5 M53.4 24 c0 3 -.6 4.5 -1.6 5.5" fill="none" stroke-width="1.4"/>'
                  f'<circle cx="46" cy="24.8" r=".75" fill="{INK}" stroke="none"/><circle cx="50" cy="24.8" r=".75" fill="{INK}" stroke="none"/>'
                  f'<path d="M46.6 28.2 h2.8" stroke-width=".7"/>')
    hat = (f'<path d="M40.5 20.5 h15" stroke-width="2.6"/><path d="M42.5 20 L43.2 7 H52.8 L53.5 20Z" fill="{INK}"/>'
           f'<path d="M43 17.5 h10" stroke="{RED}" stroke-width="1.2"/>')
    man = leg(45.5, True) + leg(50.5, False) + coat + (arm_r + arm_l if back else arm_l + arm_r) + detail + hat
    if back:  # the book is in the left hand: seen from behind it is on the right side; mirror the whole figure
        man = f'<g transform="translate(96 0) scale(-1 1)">{man}</g>'
    body = (f'<ellipse cx="48" cy="87" rx="12" ry="2" fill="{INK}" opacity=".18" stroke="none"/>'
            + f'<g>{man}{move(["0 0", "0 -1.4", "0 0", "0 -1.4", "0 0"], dur)}</g>')
    return svg(body, 'Пешеход уходит' if back else 'Пешеход идёт на зрителя', (28, 2, 40, 90))


# ---------------------------------------------------------------- merchant brig / packet boat (Karamzin's ships)
def ship():
    """A small two-masted merchant vessel: no gun ports, no navy ensign."""
    hull = (f'<path d="M14 62 L82 62 C80 69 75 74 68 76 L28 76 C21 74 16 69 14 62Z" fill="{BROWN}" stroke-width="1.4"/>'
            f'<path d="M16 66 L80 66" stroke="{GOLD}" stroke-width="1.2"/>'
            f'<path d="M14 62 L12 55 L24 56 L24 62Z" fill="{BROWN}" stroke-width="1.1"/>'
            f'<path d="M81 62 L93 53" stroke-width="1.8"/>')
    masts = f'<path d="M56 62V14M34 62V20" stroke-width="1.9"/>'
    sl = (sails(56, [(18, 15, 11), (31, 19, 13), (46, 22, 14)], 2.8)
          + sails(34, [(24, 12, 10), (36, 16, 12)], 2.8, -.5)
          + f'<path d="M34 49 L34 60 L19 60 L23 49Z" fill="{PAPER}" stroke-width="1.1"/>'
          + f'<path d="M57 20 L91 54 L62 56Z" fill="{PAPER}" stroke-width="1.1"/>')
    p0, p1 = 'M56 14 C60 12 63 15 68 13 L56 17Z', 'M56 14 C60 16 64 12 68 15 L56 17Z'
    pennant = (f'<path d="{p0}" fill="{RED}" stroke="{RED}" stroke-width=".7">'
               f'<animate attributeName="d" values="{p0};{p1};{p0}" dur="1s" repeatCount="indefinite"/></path>')
    foam = puffs(82, 74, 6, -2, 1, 3, 1.2, n=3, fill=SNOW, stroke=SEA, op=.9)
    vessel = f'<g>{masts}{sl}{pennant}{hull}{foam}{rot([-3.5, 3.5, -3.5], 48, 74, 3)}</g>'
    body = (waves(79, SEA2, 2.2, crest=False, amp=2.5)
            + f'<g>{vessel}{move(["0 0", "0 1.6", "0 0"], 1.5)}</g>'
            + waves(83, SEA, 1.3))
    return svg(body, 'Торговое судно под парусами', (0, 8, 96, 88))


# ---------------------------------------------------------------- post boat on a river or lake
def boat():
    """A lake/river post boat: rowers, a small square sail, a helmsman; calm water."""
    dur = 1.6
    hull = (f'<path d="M12 68 L84 66 C82 72 76 77 68 78 L26 78 C19 77 14 73 12 68Z" fill="{BROWN}" stroke-width="1.4"/>'
            f'<path d="M15 71 L81 69.5" stroke="{PAPER}" stroke-width="1"/>')
    mast = f'<path d="M52 67V30" stroke-width="1.8"/><path d="M44 33h16" stroke-width="1.4"/>'
    s0, s1 = 'M44 33 L60 33 C62 42 62 52 60 60 L44 60 C46 52 46 42 44 33Z', 'M44 33 L60 33 C64 42 64 52 60 60 L44 60 C48 52 48 42 44 33Z'
    sail_ = (f'<path d="{s0}" fill="{PAPER}" stroke-width="1.2"><animate attributeName="d" values="{s0};{s1};{s0}" '
             f'dur="2.8s" repeatCount="indefinite" calcMode="spline" keySplines="{spl(3)}"/></path>')

    def rower(x):  # body in the boat (the hull covers the legs), the oar over the gunwale into the water
        man = (f'<g><path d="M{x - 3} 70 C{x - 4} 63 {x - 3} 59 {x} 58 C{x + 3} 59 {x + 4} 63 {x + 3} 70Z" fill="{NAVY}" stroke-width="1"/>'
               f'<circle cx="{x}" cy="54.5" r="3.2" fill="{PAPER}" stroke-width="1"/>'
               f'<path d="M{x - 3.4} 52.6 h6.8 l-1 -2.6 h-4.8z" fill="{INK}" stroke-width=".6"/>{rot([-12, 10, -12], x, 70, dur)}</g>')
        oar = (f'<g><path d="M{x + 2} 61 L{x - 17} 85" stroke="{BROWN}" stroke-width="1.8"/>'
               f'<path d="M{x - 15} 82.5 L{x - 19.5} 88" stroke="{BROWN}" stroke-width="3.6"/>{rot([-16, 14, -16], x + 2, 61, dur)}</g>')
        return man, oar
    m1, o1 = rower(36)
    m2, o2 = rower(66)
    helm = (f'<path d="M17 70 C16 64 17 60 20 59 C23 60 24 64 23 70Z" fill="{RED}" stroke-width="1"/>'
            f'<circle cx="20" cy="55.5" r="3.1" fill="{PAPER}" stroke-width="1"/><path d="M15 67 L7 80" stroke="{BROWN}" stroke-width="2"/>'
            f'<path d="M7 80 l-2 5" stroke="{BROWN}" stroke-width="4"/>')
    craft = f'<g>{mast}{sail_}{helm}{m1}{m2}{hull}{o1}{o2}{rot([-1.5, 1.5, -1.5], 48, 76, 3.4)}</g>'
    body = (waves(80, '#8DB7BE', 3.2, crest=False, amp=1.5)
            + f'<g>{craft}{move(["0 0", "0 .8", "0 0"], 2)}</g>'
            + waves(85, SEA2, 2.4, crest=False, amp=1.6))
    return svg(body, 'Почтовая лодка', (0, 22, 96, 74))


# ---------------------------------------------------------------- the ships of the books: Homer
def square_sail(x, y, w, h, dur, fill=PAPER, stripes=True, torn=False):
    """One broad square sail on a yard, breathing; torn: the storm split it in strips (Od. 9.70)."""
    l, r = x - w / 2, x + w / 2

    def d(b):
        foot = (f'L{r - 4} {y + h - 9} L{r - 9} {y + h + 1} L{x + 3} {y + h - 12} L{x - 3} {y + h} L{l + 8} {y + h - 7} L{l + 1} {y + h - 1}'
                if torn else f'Q{x + b * .6} {y + h + 3} {l + 1} {y + h}')
        return f'M{l} {y}L{r} {y}C{r + b} {y + h * .3} {r + b} {y + h * .7} {r - 1} {y + h}{foot}C{l + b} {y + h * .7} {l + b} {y + h * .3} {l} {y}Z'
    a, b = (d(2), d(7)) if torn else (d(3), d(5.5))
    lines = ''.join(f'<path d="M{l + w * k} {y + 1}q3 {h * .45} 0 {h - (12 if torn else 2)}" fill="none" stroke-width=".6" opacity=".55"/>'
                    for k in ((.25, .5, .75) if stripes else ()))
    return (f'<path d="{a}" fill="{fill}" stroke-width="1.3"><animate attributeName="d" values="{a};{b};{a}" dur="{dur}s" '
            f'repeatCount="indefinite" calcMode="spline" keySplines="{spl(3)}"/></path>{lines}'
            f'<path d="M{l - 2} {y}h{w + 4}" stroke="{BROWN}" stroke-width="2.2"/>')


def greek(sail='full', rowing=True, storm=False, bound=False, sleeper=False, title='Корабль Одиссея'):
    """Homer's ship: long, low, black, the cheeks of the bow painted red, one mast, one square sail, a bench of oars.
    storm: heeled, sail torn; bound: Odysseus tied to the mast, sail furled (12.169-179); sleeper: asleep at the stern (13.73-80)."""
    black, dur = '#231F20', 1.5
    hull = (f'<path d="M8 66 C6 58 5 50 12 44 C10 52 14 60 20 63 L76 64 C83 63 87 58 88 48 C93 54 92 64 86 70 C82 75 76 77 70 77 L26 77 '
            f'C16 76 10 72 8 66Z" fill="{black}" stroke-width="1.2"/>'
            f'<path d="M76 64.6 C83 63.6 87 59 88.2 51 C91.6 56 90.6 64 85.4 69 C82 72 79 73 75 73Z" fill="{RED}" stroke-width=".8"/>'
            f'<ellipse cx="82" cy="67.4" rx="2.7" ry="1.6" fill="{SNOW}" stroke-width=".7"/><circle cx="82.5" cy="67.4" r=".9" fill="{INK}" stroke="none"/>'
            f'<path d="M20 66.5 L74 67.5" stroke="{GOLD}" stroke-width="1"/>'
            f'<path d="M12 44 q-3 -3 -6 -1" fill="none" stroke-width="1.8"/>')
    mast = f'<path d="M48 64V{16 if sail != "none" else 20}" stroke="{INK}" stroke-width="2.4"/>'
    if sail == 'full':
        rig = square_sail(48, 20, 38, 32, 1.1 if storm else 2.8, torn=storm)
        rig += f'<path d="M48 17 L16 62M48 17 L82 62" fill="none" stroke-width=".7" opacity=".8"/>'
    else:  # the yard lowered, the sail rolled on the deck
        rig = f'<path d="M24 62.5 h22" stroke="{PAPER}" stroke-width="4.6"/><path d="M24 62.5 h22" stroke-dasharray="1 4" stroke-width="4.6" opacity=".5"/>'
    man = ''
    if bound:
        man = (f'<path d="M44.6 64 V45 C44.6 41 51.4 41 51.4 45 V64Z" fill="{RED}" stroke-width="1"/><circle cx="48" cy="36.6" r="3.7" fill="{PAPER}" stroke-width="1"/>'
               f'<path d="M44.5 36 C44 32 52 32 51.6 36 C50 34.4 46 34.4 44.5 36Z" fill="{BROWN}" stroke-width=".7"/>'
               f'<path d="M43.6 47 h8.8M43.6 51 h8.8M43.6 55.5 h8.8M43.6 60 h8.8" stroke="{GOLD}" stroke-width="1.5"/>')
    if sleeper:
        man = (f'<path d="M20 62.6 C22 57 38 57 41 62.6Z" fill="{RED}" stroke-width="1"/><circle cx="20.5" cy="59.4" r="3.2" fill="{PAPER}" stroke-width="1"/>'
               f'<path d="M17.6 59 C17.4 55.6 22 55 23 57.4" fill="{BROWN}" stroke-width=".8"/>')
    heads = oars = ''
    if rowing:
        xs = [x for x in range(27, 76, 8) if not ((bound and 42 < x < 54) or (sleeper and x < 44))]
        for x in xs:
            heads += (f'<g><path d="M{x - 2.6} 66 L{x - 2} 60 h4 L{x + 2.6} 66Z" fill="{NAVY if x % 16 == 3 else GREEN}" stroke-width=".8"/>'
                      f'<circle cx="{x}" cy="57.4" r="2.5" fill="{PAPER}" stroke-width=".8"/>{rot([-13, 11, -13], x, 67, dur)}</g>')
        for x in range(27, 76, 8):
            oars += (f'<g><path d="M{x} 69 L{x - 9} 87" stroke="{INK}" stroke-width="2.6"/><path d="M{x} 69 L{x - 9} 87" stroke="{GOLD}" stroke-width="1.3"/>'
                     f'{rot([-20, 18, -20], x, 69, dur)}</g>')
    steer = f'<path d="M15 58 L6 84" stroke="{BROWN}" stroke-width="2.4"/><path d="M8.4 77 L5 87" stroke="{BROWN}" stroke-width="4.4"/>'
    foam = puffs(88, 76, 5, -3, 1, 4.5 if storm else 2.6, 1, n=4 if storm else 3, fill=SNOW, stroke=SEA, op=.9)
    a = [-13, 7, -13] if storm else [-2.2, 2.2, -2.2]
    craft = f'<g>{mast}{rig}{man}{heads}{hull}{oars}{steer}{foam}{rot(a, 48, 76, 1.9 if storm else 3.2)}</g>'
    sky = ''
    if storm:
        sky = (f'<g fill="{GREY}" stroke-width="1.1"><path d="M10 14 C6 14 5 8 11 8 C12 2 22 1 25 6 C31 3 37 7 34 12 C33 14 30 14 28 14Z"/>{move(["0 0", "5 0", "0 0"], 3)}</g>'
               f'<g fill="none" stroke-width="1.2" opacity=".7"><path d="M2 26 h20M0 36 h16M4 46 h12"/>{move(["-8 0", "10 0"], .8, linear=True)}</g>')
    w = 5 if storm else 2.6
    body = (waves(79, SEA2, 1.5 if storm else 2.2, crest=storm, amp=w)
            + sky + f'<g>{craft}{move(["0 0", "0 4", "0 0"] if storm else ["0 0", "0 1.2", "0 0"], 1.3 if storm else 1.7)}</g>'
            + waves(85, SEA, .9 if storm else 1.4, amp=w))
    return svg(body, title)


def raft():
    """The raft of book 5: logs, a mast with a yard, a steering oar, a wicker fence against the waves (5.252-261)."""
    logs = ''.join(f'<rect x="{14 + k % 2}" y="{70 + k * 3.4}" width="{68 - k % 2 * 2}" height="3.4" rx="1.6" fill="{BROWN}" stroke-width=".9"/>' for k in range(3))
    fence = (f'<path d="M20 62 H76 V70 H20Z" fill="{GOLD}" stroke-width="1"/>'
             + ''.join(f'<path d="M{x} 62 l5 8M{x + 5} 62 l-5 8" stroke-width=".6"/>' for x in range(21, 74, 7)))
    man = (f'<path d="M25 66 L26.5 53 C27 49 33 49 33.6 53 L35 66Z" fill="{RED}" stroke-width="1"/><circle cx="30" cy="45.6" r="3.7" fill="{PAPER}" stroke-width="1"/>'
           f'<path d="M26.4 45 C26 40.6 34 40.6 33.6 45 C32 43.4 28 43.4 26.4 45Z" fill="{BROWN}" stroke-width=".7"/>'
           f'<path d="M28 54 L17 60" stroke="{PAPER}" stroke-width="2"/>')
    steer = f'<g><path d="M20 57 L7 84" stroke="{BROWN}" stroke-width="2.2"/><path d="M9.6 78 L6 87" stroke="{BROWN}" stroke-width="4.2"/>{rot([-4, 4, -4], 18, 60, 2.4)}</g>'
    rig = (f'<path d="M54 68V16" stroke-width="2.4"/>' + square_sail(54, 21, 34, 32, 2.4)
           + '<path d="M54 17 L80 63M54 17 L38 63" fill="none" stroke-width=".7" opacity=".8"/>')
    craft = f'<g>{rig}{man}{logs}{fence}{steer}{rot([-4, 4, -4], 48, 76, 2.8)}</g>'
    return svg(waves(77, SEA2, 2.2, crest=False, amp=3) + f'<g>{craft}{move(["0 0", "0 2", "0 0"], 1.7)}</g>' + waves(82, SEA, 1.4, amp=3.4),
               'Плот Одиссея')


def wreck():
    """Odysseus astride the keel and the mast lashed together with an ox-hide rope (12.420-425)."""
    beams = (f'<path d="M8 74 L88 70" stroke="{INK}" stroke-width="8"/><path d="M8 74 L88 70" stroke="{BROWN}" stroke-width="5.6"/>'
             f'<path d="M14 79 L82 77" stroke="{INK}" stroke-width="6"/><path d="M14 79 L82 77" stroke="{GOLD}" stroke-width="3.8"/>'
             + ''.join(f'<path d="M{x} 69.5 l2 12M{x + 3} 69.3 l2 12" stroke="{PAPER}" stroke-width="1.5"/>' for x in (24, 66))
             + f'<path d="M84 70 C89 66 90 60 88 55" fill="none" stroke="{INK}" stroke-width="5"/><path d="M84 70 C89 66 90 60 88 55" fill="none" stroke="{RED}" stroke-width="2.6"/>')
    man = (f'<path d="M40 74 C38 62 40 52 47 49 C55 49 57 60 55 72Z" fill="{PAPER}" stroke-width="1.2"/>'
           f'<path d="M39.6 74 C39 67 41 63 44 62 L55.6 64 L55 72Z" fill="{RED}" stroke-width="1"/>'
           f'<path d="M52 54 C58 57 62 63 64 70" fill="none" stroke="{INK}" stroke-width="5"/><path d="M52 54 C58 57 62 63 64 70" fill="none" stroke="{PAPER}" stroke-width="3"/>'
           f'<path d="M44 54 C39 59 35 65 33 72" fill="none" stroke="{INK}" stroke-width="5"/><path d="M44 54 C39 59 35 65 33 72" fill="none" stroke="{PAPER}" stroke-width="3"/>'
           f'<circle cx="51" cy="42.6" r="5.2" fill="{PAPER}" stroke-width="1.2"/>'
           f'<path d="M45.6 43 C44 36 53 34 56 39.6 C53 39 50 40 49 43 C48 45 46 46 45.6 43Z" fill="{BROWN}" stroke-width=".9"/>'
           f'<path d="M50 47 q4 3 5.6 -1.6" fill="{BROWN}" stroke-width=".8"/>{rot([-5, 5, -5], 47, 72, 2.2)}</g>')
    man = '<g>' + man
    bits = f'<g><path d="M2 88 l12 -3M74 90 l14 -2" stroke="{BROWN}" stroke-width="3"/>{move(["0 0", "3 -2", "0 0"], 1.9)}</g>'
    craft = f'<g>{man}{beams}{rot([-7, 7, -7], 48, 76, 2.4)}</g>'
    return svg(waves(74, SEA2, 1.8, crest=True, amp=4) + f'<g>{craft}{move(["0 0", "0 3.4", "0 0"], 1.5)}</g>' + waves(82, SEA, 1.1, amp=4.6) + bits,
               'Одиссей на обломках корабля', (0, 28, 96, 68))


# ---------------------------------------------------------------- the ships of the books: Marco Polo
def flag(x, y, color):
    p0, p1 = f'M{x} {y} C{x + 5} {y - 2} {x + 8} {y + 2} {x + 14} {y} V{y + 7} C{x + 8} {y + 9} {x + 5} {y + 5} {x} {y + 7}Z', f'M{x} {y} C{x + 5} {y + 2} {x + 8} {y - 2} {x + 14} {y + 1} V{y + 8} C{x + 8} {y + 5} {x + 5} {y + 9} {x} {y + 7}Z'
    return (f'<path d="{p0}" fill="{color}" stroke-width=".9"><animate attributeName="d" values="{p0};{p1};{p0}" dur="1.1s" repeatCount="indefinite"/></path>')


def nave():
    """A Mediterranean round ship of the 13th century: a tall round hull, two masts with lateen sails, two steering oars."""
    hull = (f'<path d="M10 54 C10 66 16 77 28 78 L68 78 C80 77 87 66 89 51 L79 55 C66 60 32 60 20 57Z" fill="{BROWN}" stroke-width="1.4"/>'
            f'<path d="M13 64 C30 68 68 68 86 61M16 70 C32 73 66 73 82 68" fill="none" stroke="{GOLD}" stroke-width="1.1"/>'
            f'<path d="M8 48 L22 50 L22 57 L10 55Z" fill="{RED}" stroke-width="1"/>'
            f'<path d="M12 48v-4M16.5 48.6v-4M21 49.4v-4" stroke-width="1.6"/>')
    masts = '<path d="M62 60 L64 13M33 60 L34 24" stroke-width="2.2"/>'
    sl = tri(80, 38, 44, 6, 56, 2.8, RED) + tri(46, 40, 17, 16, 56, 2.8, None)
    steer = f'<path d="M20 58 L9 84" stroke="{BROWN}" stroke-width="2.4"/><path d="M12 77 L8 87" stroke="{BROWN}" stroke-width="4.6"/>'
    foam = puffs(86, 77, 5, -2, 1, 3, 1.2, fill=SNOW, stroke=SEA, op=.9)
    craft = f'<g>{masts}{sl}{hull}{steer}{foam}{rot([-3, 3, -3], 48, 76, 3)}</g>'
    return svg(waves(80, SEA2, 2.2, crest=False) + f'<g>{craft}{move(["0 0", "0 1.5", "0 0"], 1.6)}</g>' + waves(84, SEA, 1.3), 'Средиземноморский корабль XIII века')


def tri(xf, yf, xa, ya, foot, dur, stripe):
    """Lateen sail: the yard runs from the low fore end (xf, yf) up to the peak (xa, ya); the sail hangs to the foot."""
    def d(b):
        return f'M{xf} {yf} L{xa} {ya} C{xa - 3 + b} {(ya + foot) / 2} {xa - 2 + b} {foot - 8} {xa + 1} {foot} C{(xa + xf) / 2} {foot + 3} {xf - 6 + b} {foot - 4} {xf} {yf}Z'
    a, b = d(0), d(3.4)
    mx, my = (xf + xa) / 2, (yf + ya) / 2
    return (f'<path d="{a}" fill="{PAPER}" stroke-width="1.3"><animate attributeName="d" values="{a};{b};{a}" dur="{dur}s" '
            f'repeatCount="indefinite" calcMode="spline" keySplines="{spl(3)}"/></path>'
            + (f'<path d="M{xa + 1} {(ya + foot) / 2} L{(mx + xf) / 2} {(my + foot) / 2 + 4}" stroke="{stripe}" stroke-width="2.8" opacity=".85"/>' if stripe else '')
            + f'<path d="M{xf + 3} {yf + 2.6} L{xa - 2} {ya - 2}" stroke="{BROWN}" stroke-width="2.3"/>')


def galley():
    """The galley the king of Armenia gave the brothers (chapter XII): long, low, many oars, one lateen sail."""
    hull = (f'<path d="M7 62 L16 64 L80 65 L95 60 C90 69 84 75 74 77 L26 77 C15 76 9 70 7 62Z" fill="{RED}" stroke-width="1.3"/>'
            f'<path d="M12 69 L87 69.5" stroke="{GOLD}" stroke-width="1.3"/>'
            f'<path d="M7 62 C5 52 10 46 20 46 C24 50 25 58 24 64Z" fill="{NAVY}" stroke-width="1.1"/><path d="M10 54h13" stroke="{GOLD}" stroke-width="1"/>')
    masts = '<path d="M50 65 L52 14" stroke-width="2.3"/>'
    heads = ''.join(f'<g><circle cx="{x}" cy="60.6" r="2.3" fill="{PAPER}" stroke-width=".8"/>{move(["-1.5 0", "1.5 0", "-1.5 0"], 1.4)}</g>' for x in range(31, 78, 6))
    oars = ''.join(f'<g><path d="M{x} 70 L{x - 8} 87" stroke="{INK}" stroke-width="2.4"/><path d="M{x} 70 L{x - 8} 87" stroke="{PAPER}" stroke-width="1.1"/>'
                   f'{rot([-19, 17, -19], x, 70, 1.4)}</g>' for x in range(28, 80, 6))
    craft = (f'<g>{masts}{tri(74, 38, 32, 8, 55, 2.6, None)}{flag(52, 10, GOLD)}{heads}{hull}{oars}{puffs(92, 76, 4, -2, 1, 2.8, 1.1, fill=SNOW, stroke=SEA, op=.9)}'
             f'{rot([-1.8, 1.8, -1.8], 48, 76, 3)}</g>')
    return svg(waves(79, SEA2, 2.2, crest=False, amp=2.4) + f'<g>{craft}{move(["0 0", "0 1.1", "0 0"], 1.7)}</g>' + waves(85, SEA, 1.4, amp=2.4), 'Галера')


def junk():
    """The Great Khan's ship (chapter XIX): four masts, battened sails, a high stern."""
    hull = (f'<path d="M6 50 L20 53 L22 60 L78 61 L92 52 C91 64 86 74 76 78 L22 78 C12 74 7 64 6 50Z" fill="{BROWN}" stroke-width="1.4"/>'
            f'<path d="M9 63 C30 68 70 68 89 62" fill="none" stroke="{GOLD}" stroke-width="1.3"/>'
            f'<path d="M5 44 L20 46 L21 54 L6 51Z" fill="{RED}" stroke-width="1"/><path d="M10 46v5M15 46.6v5" stroke-width=".9"/>'
            f'<circle cx="83" cy="62.5" r="2.4" fill="{SNOW}" stroke-width=".9"/><circle cx="83.6" cy="62.5" r="1" fill="{INK}" stroke="none"/>')

    def batten(x, y, w, h, begin):
        def d(b):
            return f'M{x - w * .3} {y + 3} L{x + w * .55} {y} C{x + w * .7 + b} {y + h * .4} {x + w * .72 + b} {y + h * .7} {x + w * .6} {y + h} L{x - w * .4} {y + h}Z'
        a, b = d(0), d(2.4)
        bat = ''.join(f'<path d="M{x - w * .33} {y + h * k + 2} L{x + w * .66} {y + h * k}" stroke="{RED}" stroke-width="1.1"/>' for k in (.2, .4, .6, .8))
        return (f'<path d="M{x} 62V{y - 4}" stroke-width="2"/><path d="{a}" fill="{GOLD}" stroke-width="1.1"><animate attributeName="d" values="{a};{b};{a}" '
                f'dur="2.8s" begin="{begin}s" repeatCount="indefinite" calcMode="spline" keySplines="{spl(3)}"/></path>{bat}')
    sl = batten(17, 24, 13, 20, 0) + batten(35, 11, 20, 42, -.5) + batten(57, 15, 18, 39, -1) + batten(77, 27, 13, 25, -1.5)
    rudder = f'<path d="M8 62 L4 84 L14 84 L15 74Z" fill="{BROWN}" stroke-width="1.1"/>'
    craft = f'<g>{rudder}{sl}{flag(35, 1, RED)}{hull}{puffs(88, 77, 5, -2, 1, 3, 1.2, fill=SNOW, stroke=SEA, op=.9)}{rot([-2.4, 2.4, -2.4], 48, 76, 3.4)}</g>'
    return svg(waves(80, SEA2, 2.2, crest=False) + f'<g>{craft}{move(["0 0", "0 1.4", "0 0"], 1.8)}</g>' + waves(84, SEA, 1.4), 'Джонка великого хана')


MARKERS = {'greek': greek,
           'greek-storm': lambda: greek(rowing=False, storm=True, title='Корабль Одиссея в бурю'),
           'greek-sirens': lambda: greek(sail='none', bound=True, title='Одиссей привязан к мачте'),
           'greek-sleep': lambda: greek(sail='none', sleeper=True, title='Корабль феаков: Одиссей спит у кормы'),
           'raft': raft, 'wreck': wreck, 'nave': nave, 'galley': galley, 'junk': junk,
           'frigate': frigate, 'steamer': steamer, 'ship': ship, 'boat': boat, 'carriage': carriage, 'sledge': sledge,
           'rider': rider, 'walker': walker, 'train': train,
           'frigate-s': frigate_s, 'frigate-n': frigate_n, 'carriage-s': carriage_s, 'carriage-n': carriage_n,
           'sledge-s': sledge_s, 'sledge-n': sledge_n, 'rider-s': rider_s, 'rider-n': rider_n,
           'walker-s': lambda: walker_fb(False), 'walker-n': lambda: walker_fb(True)}

# before 1700 the walker wears a long gown and a hood instead of the tail coat and the top hat (Polo, Clavijo)
def walker_old(fn, fb):
    s = fn()
    hats = ([f'<path d="M40.5 20.5 h15" stroke-width="2.6"/><path d="M42.5 20 L43.2 7 H52.8 L53.5 20Z" fill="{INK}"/>', f'<path d="M43 17.5 h10" stroke="{RED}" stroke-width="1.2"/>'] if fb else
            [f'<path d="M40.5 20.5 h16" stroke-width="2.6"/><path d="M42.5 20 L43.4 7 H53.6 L54.5 20Z" fill="{INK}"/>', f'<path d="M43 17.5 h11" stroke="{RED}" stroke-width="1.2"/>'])
    coat = f'<path d="M40.5 33 C40.5 30.5 55.5 30.5 55.5 33 L58 61 L38 61Z" fill="{NAVY}"' if fb else f'<path d="M41.5 33 C41.5 30.5 54.5 30.5 54.5 33 L56.5 58 L39.5 58Z" fill="{NAVY}"'
    gown = f'<path d="M40.5 33 C40.5 30.5 55.5 30.5 55.5 33 L60 76 L36 76Z" fill="{NAVY}"'
    for x in hats + [coat]:
        assert s.count(x) == 1, x
    hood = (f'<path d="M41.8 23.5 C40.5 13.5 56 13 55 23 C51 20.6 46 20.6 41.8 23.5Z" fill="{RED}" stroke-width="1.2"/>'
            f'<path d="M43 17 C39 17 37.5 22 38.5 28" fill="none" stroke="{RED}" stroke-width="3"/>')
    return s.replace(hats[0], hood).replace(hats[1], '').replace(coat, gown)


MARKERS.update({'walker-old': lambda: walker_old(walker, False), 'walker-old-s': lambda: walker_old(lambda: walker_fb(False), True),
                'walker-old-n': lambda: walker_old(lambda: walker_fb(True), True)})

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for name, fn in MARKERS.items():
        with open(os.path.join(OUT, name + '.svg'), 'w', encoding='utf-8') as f:
            f.write(fn())
        print(name, os.path.getsize(os.path.join(OUT, name + '.svg')))
