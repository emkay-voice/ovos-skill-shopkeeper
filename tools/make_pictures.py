"""Draws pictures/*.svg and the icon: python tools/make_pictures.py

Every picture is 200 x 200 and stands on the line y=180, so a small cola can be
drawn smaller and still stand on the counter. All drawn here, nothing borrowed.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rect(x, y, w, h, fill, r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>'


def path(d, fill="none", stroke=None, width=4):
    line = f' stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"' if stroke else ""
    return f'<path d="{d}" fill="{fill}"{line}/>'


def dot(x, y, r, fill):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'


def group(x, y, scale, inner):
    return f'<g transform="translate({x} {y}) scale({scale})">{inner}</g>'


BUN, BUN_DARK, SEED = "#e5a04b", "#c98232", "#fbe8c0"
LETTUCE, LETTUCE_DARK = "#7cb844", "#5f9a30"
CHEESE, TOMATO, ONION = "#ffc933", "#dd4433", "#f6eef5"
BEEF, BEEF_DARK = "#7a4427", "#5f331c"


def leaf(y):
    return path(f"M24 {y} q9 16 19 2 q10 16 19 2 q10 16 19 2 q10 16 19 2 q10 16 19 2 q10 16 19 2 q10 16 19 2 q9 12 19 -2 "
                f"v-8 h-152z", LETTUCE)


def burger(layers):
    """A bun with layers in between, from the top: [(height, drawing(y))]."""
    height = sum(h for h, _ in layers)
    top = 156 - height
    out = [path(f"M26 {top} C26 {top - 74} 174 {top - 74} 174 {top} Z", BUN),
           path(f"M26 {top} C26 {top - 18} 30 {top - 30} 38 {top - 38} C36 {top - 14} 60 {top - 9} 174 {top - 9} V{top} Z", BUN_DARK)]
    for x, y in ((70, 40), (98, 47), (128, 41), (84, 27), (114, 29), (144, 25), (56, 24)):
        out.append(f'<ellipse cx="{x}" cy="{top - y}" rx="5" ry="3" fill="{SEED}"/>')
    y = top
    filling = []
    for h, draw in layers:
        filling.append(draw(y))
        y += h
    out += reversed(filling)
    out += [path("M28 156 H172 V164 Q172 180 154 180 H46 Q28 180 28 164 Z", BUN), rect(28, 156, 144, 5, BUN_DARK)]
    return "".join(out)


def patty(fill, dark):
    return lambda y: rect(22, y, 156, 20, fill, 10) + dot(50, y + 8, 2, dark) + dot(84, y + 12, 2, dark) \
        + dot(118, y + 7, 2, dark) + dot(150, y + 12, 2, dark)


def cheese(y):
    return path(f"M24 {y} H176 L164 {y + 8} H150 L132 {y + 24} L114 {y + 8} H84 L64 {y + 20} L46 {y + 8} H34 Z", CHEESE)


def tomato(y):
    return rect(32, y, 62, 9, TOMATO, 4) + rect(104, y, 62, 9, TOMATO, 4)


def onion(y):
    return rect(36, y, 50, 6, ONION, 3) + rect(96, y, 58, 6, ONION, 3)


def pickle(y):
    return rect(46, y, 36, 7, "#8fa83a", 3) + rect(112, y, 36, 7, "#8fa83a", 3)


BURGERS = {
    "hamburger": burger([(6, onion), (7, pickle), (20, patty(BEEF, BEEF_DARK))]),
    "cheeseburger": burger([(6, onion), (7, pickle), (8, cheese), (20, patty(BEEF, BEEF_DARK))]),
    "chicken-burger": burger([(10, leaf), (5, lambda y: rect(34, y, 132, 7, "#fff6dd", 3)), (20, patty("#d9913c", "#b36f22"))]),
    "veggie-burger": burger([(10, leaf), (9, tomato), (20, patty("#8a9a45", "#66752c"))]),
}


def cup(liquid, mark="", lid="#f4f4f4", body=None):
    """A drink with a lid and a straw."""
    return (path("M112 62 L124 16 L146 10", stroke="#e8554a", width=8)
            + path("M52 66 H148 L138 180 H62 Z", body or liquid)
            + path("M52 66 H74 L80 180 H62 Z", "#ffffff33")
            + rect(44, 54, 112, 14, lid, 6) + mark)


def soda(liquid, label):
    return cup(liquid, path("M55 100 H145 L142 140 H58 Z", "#ffffff") + label)


def fries():
    out = []
    for x, y, tilt in ((58, 58, -9), (72, 40, -5), (86, 50, -3), (100, 32, 1), (114, 46, 3), (128, 38, 6), (142, 58, 10)):
        out.append(f'<g transform="rotate({tilt} {x} 110)">{rect(x - 7, y, 14, 90, "#ffd14d", 2)}'
                   f'{rect(x + 2, y, 5, 90, "#eeb32f", 2)}</g>')
    return "".join(out) + path("M44 92 Q100 122 156 92 L142 180 H58 Z", "#d8432f") + path("M58 180 L44 92 Q52 97 62 100 L72 180 Z", "#b93322") \
        + path("M88 134 q12 14 24 0", stroke="#ffffff", width=5) + dot(88, 124, 4, "#ffffff") + dot(112, 124, 4, "#ffffff")


def nuggets():
    def one(x, y, turn):
        return f'<g transform="translate({x} {y}) rotate({turn})">' + path(
            "M-24 2 C-26 -18 -6 -20 4 -17 C20 -20 28 -4 24 8 C20 20 2 18 -8 17 C-20 18 -24 12 -24 2 Z", "#dd9a3e") \
            + path("M-14 -6 q6 -5 12 -3", stroke="#f2bd6b", width=4) + dot(8, 4, 2.5, "#b97524") + dot(-4, 8, 2, "#b97524") + "</g>"
    return one(66, 92, -12) + one(112, 82, 14) + one(144, 100, -6) + one(88, 110, 8) + one(126, 114, 20) \
        + path("M32 112 H168 L154 180 H46 Z", "#f2e3c6") + path("M32 112 H168 L166 122 H34 Z", "#d9c6a0") \
        + rect(78, 134, 44, 26, "#d8432f", 13) + path("M88 146 q12 10 24 0", stroke="#ffffff", width=4)


def shake(colour, top):
    return (path("M108 40 L120 8", stroke="#4aa3df", width=8)
            + path("M56 84 H144 L132 180 H68 Z", colour) + path("M56 84 H76 L82 180 H68 Z", "#ffffff44")
            + path("M48 84 Q46 60 72 62 Q74 36 100 38 Q128 36 128 62 Q154 60 152 84 Z", "#fffaf0") + rect(48, 80, 104, 9, "#eadfcb", 4) + top)


def ice_cream():
    return (path("M66 104 H134 L112 180 H88 Z", "#dfa257") + path("M76 120 L116 166 M124 120 L86 166", stroke="#bf8138", width=3)
            + rect(60, 94, 80, 14, "#c98a3f", 6)
            + path("M58 94 Q54 74 78 74 Q66 56 88 54 Q84 32 108 20 Q106 34 116 44 Q134 54 122 72 Q146 76 142 94 Z", "#fff8ea")
            + path("M72 84 Q100 92 128 80 M84 64 Q102 70 116 60", stroke="#e6dac2", width=4))


def coffee():
    return (path("M78 50 q-8 -12 0 -22 M100 46 q-8 -12 0 -24 M122 50 q-8 -12 0 -22", stroke="#c9c2b8", width=5)
            + path("M52 74 H148 L138 180 H62 Z", "#f7f1e6") + path("M55 104 H145 L140 152 H60 Z", "#8a5a36") + rect(46, 62, 108, 15, "#5a3a24", 7)
            + path("M88 128 q12 12 24 0", stroke="#ffffff", width=5))


def water():
    return (rect(84, 22, 32, 16, "#2f7fc1", 4) + path("M86 38 H114 V54 Q134 64 134 84 V170 Q134 180 124 180 H76 Q66 180 66 170 V84 Q66 64 86 54 Z", "#bfe3f7")
            + rect(66, 96, 68, 42, "#2f7fc1") + path("M76 120 q8 -10 16 0 t16 0 t16 0", stroke="#ffffff", width=5)
            + path("M76 150 V168", stroke="#ffffff", width=5))


def sausage(y, colour="#c4472f"):
    return path(f"M20 {y} Q100 {y + 22} 180 {y}", stroke=colour, width=22) + path(f"M30 {y - 2} Q100 {y + 16} 168 {y - 3}", stroke="#ffffff55", width=4)


def hot_dog(colour, top, bread="#e5a04b"):
    return (path("M26 120 Q28 92 60 96 Q100 104 140 96 Q172 92 174 120 L166 138 H34 Z", "#c98232") + sausage(110, colour) + top
            + path("M24 122 Q100 148 176 122 Q182 180 140 180 H60 Q18 180 24 122 Z", bread)
            + path("M44 150 Q100 166 152 150", stroke="#f2bd6b", width=5))


MUSTARD = path("M36 106 q10 -12 20 2 t20 4 t20 2 t20 -2 t20 -4 t20 -4", stroke="#ffc933", width=6)
TOPPING = "".join(rect(40 + 17 * i, 88 + (i % 2) * 7, 12, 8, c, 3) for i, c in enumerate(
    ("#8fa83a", "#f6eef5", "#c98232", "#8fa83a", "#c98232", "#f6eef5", "#8fa83a")))


def french_hot_dog():
    return (path("M66 76 Q66 180 78 180 H122 Q134 180 134 76 Z", "#e5a04b") + path("M66 76 Q66 180 78 180 H88 Q78 140 80 76 Z", "#c98232")
            + f'<ellipse cx="100" cy="76" rx="34" ry="11" fill="#8f5a24"/>' + path("M100 78 V40", stroke="#c4472f", width=36)
            + path("M90 62 V42", stroke="#ffffff55", width=5) + path("M78 76 q10 8 22 4 t22 -4", stroke="#ffe9a8", width=8))


def sausage_plate():
    return (f'<ellipse cx="100" cy="152" rx="88" ry="28" fill="#e7e2d8"/><ellipse cx="100" cy="147" rx="76" ry="21" fill="#ffffff"/>'
            + path("M44 128 Q92 158 150 124", stroke="#c4472f", width=22) + path("M50 126 Q94 150 142 124", stroke="#ffffff55", width=4)
            + dot(66, 158, 10, "#d8432f") + dot(138, 156, 10, "#ffc933") + rect(112, 88, 52, 26, "#e5a04b", 12))


def chocolate_milk():
    return (rect(70, 20, 60, 14, "#5a3a24", 4) + path("M74 34 H126 V60 L138 84 V172 Q138 180 130 180 H70 Q62 180 62 172 V84 L74 60 Z", "#8a5a36")
            + rect(62, 100, 76, 48, "#fff3dc") + path("M88 120 q12 14 24 0", stroke="#5a3a24", width=5) + path("M72 88 V96 M72 154 V170", stroke="#ffffff66", width=5))


def dip(colour, shine, mark=""):
    return (path("M36 112 H164 L148 180 H52 Z", "#8fb3c4") + path("M36 112 H58 L70 180 H52 Z", "#6f97aa")
            + f'<ellipse cx="100" cy="112" rx="68" ry="24" fill="#6f97aa"/><ellipse cx="100" cy="112" rx="58" ry="18" fill="{colour}"/>'
            + path("M62 110 q16 -12 36 -6 t34 2", stroke=shine, width=6) + mark)


COLA = soda("#4a2318", path("M76 120 q12 -12 24 0 t24 0", stroke="#d8432f", width=7))
PICTURES = {
    **BURGERS,
    "cola": COLA,
    "cola-zero": soda("#1f1a1a", path("M100 106 q16 0 16 14 t-16 14 t-16 -14 t16 -14 Z", stroke="#1f1a1a", width=7)),
    "orange-soda": soda("#f28a24", dot(100, 120, 14, "#f28a24") + path("M100 106 q2 -8 12 -6", stroke="#5f9a30", width=5)),
    "water": water(), "coffee": coffee(), "fries": fries(), "nuggets": nuggets(), "ice-cream": ice_cream(),
    "shake-vanilla": shake("#fbe7a8", dot(92, 52, 4, "#e3c35b") + dot(112, 62, 4, "#e3c35b")),
    "shake-strawberry": shake("#f49ab0", path("M86 54 q14 -12 28 0 q-2 20 -14 26 q-12 -6 -14 -26 Z", "#dd3b4f") + path("M90 50 l10 6 l10 -6", stroke="#5f9a30", width=5)),
    "shake-chocolate": shake("#8a5a36", path("M76 66 q12 -16 24 -6 t24 2", stroke="#5a3a24", width=6)),
    "dip-ketchup": dip("#cf2f22", "#ee6a58"), "dip-mayo": dip("#fbf0c9", "#ffffff"),
    "dip-remoulade": dip("#e8c840", "#f7e48a", "".join(dot(x, y, 3, "#6f9a35") for x, y in ((72, 118), (96, 122), (122, 117), (138, 110)))),
    "dip-barbecue": dip("#6b2a17", "#a4553a"),
    "hot-dog": hot_dog("#c4472f", MUSTARD),
    "hot-dog-all": hot_dog("#c4472f", TOPPING + MUSTARD),
    "hot-dog-vegan": hot_dog("#a9743f", path("M48 98 q8 -12 16 0 t16 2 t16 0 t16 0 t16 -2 t16 -2", stroke=LETTUCE, width=8)),
    "french-hot-dog": french_hot_dog(), "sausage-plate": sausage_plate(), "chocolate-milk": chocolate_milk(),
}
for name, art in BURGERS.items():
    PICTURES[f"meal-{name}"] = group(-4, 58, 0.64, PICTURES["fries"]) + group(96, 60, 0.64, soda("#9a8d84", "")) \
        + group(34, 61, 0.66, art)


def svg(inner):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">{inner}</svg>\n'


def icon():
    """Emkay's tile family: one colour, one white symbol - an awning over a counter."""
    white = []
    for i in range(4):
        x = 116 + i * 70
        white.append(path(f"M{x} 148 h70 v66 a35 35 0 0 1 -70 0 Z", "#ffffff" if i % 2 == 0 else "#ffffff99"))
    white.append(path("M146 268 V380 H366 V268", stroke="#ffffff", width=26))
    white.append(rect(112, 366, 288, 30, "#ffffff", 15))
    white.append(path("M218 308 q38 36 76 0", stroke="#ffffff", width=22))
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">'
            f'{rect(0, 0, 512, 512, "#c8452d", 96)}{"".join(white)}</svg>\n')


if __name__ == "__main__":
    for name, art in PICTURES.items():
        (ROOT / "pictures" / f"{name}.svg").write_text(svg(art), encoding="utf-8")
    (ROOT / "icon.svg").write_text(icon(), encoding="utf-8")
    print(len(PICTURES), "pictures")
