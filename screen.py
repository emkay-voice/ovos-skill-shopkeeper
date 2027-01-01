"""The screen: one picture (SVG) with what was just ordered and the order so far.

An extra, never a must: everything on it is also said. Choices are not drawn
here; they are shown as pictures to tap (SYSTEM_select, in __init__.py).
"""
import base64
import re
from html import escape

FONT = 'font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif"'
INK, SOFT, PAPER, WALL = "#2b211c", "#7d6e64", "#fffdf8", "#fdf1dc"


def data_url(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def text(x, y, size, words, fill=INK, anchor="start", weight=400, width=None):
    """A line of text, drawn narrower when it would be too long."""
    if width and len(words) * size * 0.54 > width:
        size = max(size * 0.72, width / (len(words) * 0.54))
        most = int(width / (size * 0.54))
        if len(words) > most:
            words = words[:most - 1].rstrip() + "…"
    return (f'<text x="{x}" y="{y}" {FONT} font-size="{size:.1f}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{escape(words)}</text>')


def place(svg, x, y, size, scale=1.0):
    """A shop's picture at a place, standing on its bottom line; small ones are smaller."""
    if not svg:
        return ""
    inner = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S)
    small = size * scale
    return (f'<svg x="{x + (size - small) / 2:.1f}" y="{y + (size - small) * 0.9:.1f}" width="{small:.1f}" height="{small:.1f}" '
            f'viewBox="0 0 200 200">{inner.group(1) if inner else ""}</svg>')


def picture(shop, item, opts=None):
    """One item alone, as a picture to choose by."""
    svg, scale = shop.picture(item, opts)
    return data_url(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200">{place(svg, 0, 0, 200, scale)}</svg>') if svg else ""


def awning(width, colour, title):
    stripes, n = [], max(8, width // 50)
    step = width / n
    for i in range(n):
        fill = colour if i % 2 == 0 else "#ffffff"
        stripes.append(f'<path d="M{i * step:.1f} 0 h{step:.1f} v58 a{step / 2:.1f} 16 0 0 1 -{step:.1f} 0 Z" fill="{fill}"/>')
    size = 26
    sign = len(title) * size * 0.56 + 44
    return ("".join(stripes) + f'<rect x="{(width - sign) / 2:.1f}" y="12" width="{sign:.1f}" height="42" rx="21" fill="{PAPER}" '
            f'stroke="{colour}" stroke-width="3"/>' + text(width / 2, 42, size, title, anchor="middle", weight=700))


def receipt(counter, x, y, width, height, number=None):
    """The order on a slip of paper: pictures, names, prices and the total."""
    shop, words = counter.shop, counter.words
    teeth = "".join(f"l-{width / 40:.2f} {8 if i % 2 == 0 else -8} " for i in range(40))
    out = [f'<path d="M{x} {y} h{width} v{height} {teeth}Z" fill="#00000018" transform="translate(4 5)"/>',
           f'<path d="M{x} {y} h{width} v{height} {teeth}Z" fill="{PAPER}"/>',
           text(x + 20, y + 36, 22, words["screen.order"], weight=700)]
    if number:
        out.append(text(x + width - 20, y + 36, 22, f"{words['screen.number']} {number}", anchor="end", weight=700))
    top, bottom = y + 50, y + height - 62
    lines = counter.lines
    row = min(54.0, (bottom - top) / max(1, min(len(lines), 8)))
    hidden = max(0, len(lines) - 8)
    shown = lines[hidden:]                       # the newest are the ones to check
    for i, line in enumerate(shown):
        at = top + i * row
        if line["id"] == counter.state["focus"] and not number:
            out.append(f'<rect x="{x + 8}" y="{at + 1:.1f}" width="{width - 16}" height="{row - 2:.1f}" rx="10" fill="{shop.data.get("colour", "#c8452d")}1f"/>')
        item = line["item"]
        if item:
            art, scale = shop.picture(item, line["opts"])
            out.append(place(art, x + 14, at + 3, row - 6, scale))
            price = shop.money(shop.price(line), short=True) if not counter._missing(line) else "…"
        else:
            out.append(text(x + 14 + row / 2, at + row * 0.68, row * 0.6, "?", SOFT, "middle", 700))
            price = "…"
        size = min(19, row * 0.4)
        name, rest = counter.line_parts(line, digits=True) if item else ("…", "")
        room = width - row - 96
        out.append(text(x + 20 + row, at + row * (0.45 if rest else 0.62), size, name[:1].upper() + name[1:], width=room))
        if rest:
            out.append(text(x + 20 + row, at + row * 0.82, size * 0.78, rest, SOFT, width=room))
        out.append(text(x + width - 18, at + row * 0.62, size, price, SOFT, "end"))
    foot = y + height - 50
    out.append(f'<path d="M{x + 18} {foot} H{x + width - 18}" stroke="{SOFT}" stroke-width="2" stroke-dasharray="6 6"/>')
    out.append(text(x + 20, foot + 34, 25, words["screen.total"], weight=700))
    out.append(text(x + width - 20, foot + 34, 25, shop.money(counter.total, short=True), anchor="end", weight=700))
    return "".join(out)


def board(counter, x, y, width, height):
    """The menu board: every item with picture, name and price."""
    shop = counter.shop
    items = list(shop.items)
    columns = max(3, round((len(items) * width / height) ** 0.5))
    rows = -(-len(items) // columns)
    w, h = width / columns, height / rows
    size = min(w * 0.72, h - 46)
    out = []
    for i, item in enumerate(items):
        left, top = x + (i % columns) * w, y + (i // columns) * h
        out.append(f'<rect x="{left + 5:.1f}" y="{top + 4:.1f}" width="{w - 10:.1f}" height="{h - 8:.1f}" rx="14" fill="{PAPER}"/>')
        art, _ = shop.picture(item)
        out.append(place(art, left + (w - size) / 2, top + 4, size))
        name = shop.name(item)
        out.append(text(left + w / 2, top + h - 28, 15, name[:1].upper() + name[1:], anchor="middle", weight=600, width=w - 16))
        line = {"item": item, "n": 1, "extra": [], "without": [],
                "opts": {c: min(o, key=o.get) for c, o in shop.choices(item).items()}}
        out.append(text(left + w / 2, top + h - 11, 13, shop.money(shop.price(line), short=True), SOFT, "middle"))
    return "".join(out)


def draw(counter, show="order", standing=False):
    """The whole screen; `show` is order, menu or done."""
    width, height = (480, 800) if standing else (640, 560)     # nearly square: a face may stand beside it
    shop = counter.shop
    colour = shop.data.get("colour", "#c8452d")
    out = [f'<rect width="{width}" height="{height}" fill="{WALL}"/>']
    if show == "menu" or not counter.lines:
        out.append(board(counter, 10, 80, width - 20, height - 108))
    else:
        focus = counter._line(counter.state["focus"]) or counter.lines[-1]
        number = counter.number if show == "done" else None
        x, y, size = (115, 84, 250) if standing else (28, 130, 210)
        out.append(f'<rect x="{x - 14}" y="{y + size * 0.9:.1f}" width="{size + 28}" height="14" rx="7" fill="{colour}"/>')
        if focus["item"]:
            art, scale = shop.picture(focus["item"], focus["opts"])
            out.append(place(art, x, y, size, scale))
            if focus["n"] > 1:
                out.append(f'<circle cx="{x + size - 18}" cy="{y + 40}" r="32" fill="{colour}"/>'
                           + text(x + size - 18, y + 51, 30, f"{focus['n']}×", "#ffffff", "middle", 700))
        else:
            out.append(text(x + size / 2, y + size * 0.8, size * 0.7, "?", colour, "middle", 700))
        if focus["item"]:
            name, rest = counter.line_parts(focus, digits=True)
            under = y + size * 0.9
            out.append(text(x + size / 2, under + 42, 22, name[:1].upper() + name[1:], anchor="middle", weight=600, width=size + 34))
            out.append(text(x + size / 2, under + 64, 17, rest, SOFT, "middle", width=size + 34))
        slip = (24, 392, 432, 366) if standing else (276, 88, 348, 430)
        out.append(receipt(counter, *slip, number=number))
    out.append(text(width / 2, height - 10, 13, counter.words["screen.demo"], SOFT, "middle"))
    out.append(awning(width, colour, shop.text("title")))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">{"".join(out)}</svg>'
