"""A shop is a folder of data: what it sells (shop.json), what things are called
in each language (<lang>.json) and pictures (svg). No code, so a new shop is
made by writing files. docs/make-a-shop.md tells how.
"""
import json
import re
from pathlib import Path

from .understand import phrases

HERE = Path(__file__).resolve().parent
SHOPS = HERE / "shops"
PICTURES = HERE / "pictures"


class ShopError(ValueError):
    """The shop's files don't fit together; the message says where."""


def language(lang, folder):
    """The language file to use: "da" and "da-dk" both find da-DK; English otherwise."""
    have = [p.stem for p in Path(folder).glob("*.json") if re.fullmatch(r"[a-z]{2}-[A-Z]{2}", p.stem)]
    for name in have:
        if name.lower() == (lang or "").lower():
            return name
    for name in have:
        if name[:2] == (lang or "")[:2].lower():
            return name
    return "en-US" if "en-US" in have else (have or [None])[0]


def find(shop_id, folder=None):
    """The shop's folder: the user's own shops first, then those that come along."""
    for place in (folder, SHOPS):
        if place and re.fullmatch(r"[\w-]+", shop_id or ""):
            path = Path(place).expanduser() / shop_id
            if (path / "shop.json").is_file():
                return path
    return None


def every(folder=None):
    """The ids of all shops there are."""
    ids = []
    for place in (folder, SHOPS):
        if place and Path(place).expanduser().is_dir():
            ids += [p.parent.name for p in sorted(Path(place).expanduser().glob("*/shop.json"))]
    return list(dict.fromkeys(ids))


class Shop:

    def __init__(self, path, lang):
        self.path = Path(path)
        self.id = self.path.name
        self.data = json.loads((self.path / "shop.json").read_text(encoding="utf-8"))
        self.items = self.data["items"]
        self.lang = language(lang, self.path)
        if not self.lang:
            raise ShopError(f"{self.id}: no language file, such as en-US.json")
        self.texts = json.loads((self.path / f"{self.lang}.json").read_text(encoding="utf-8"))
        self.check()

    def check(self):
        """Say what is wrong now, not in the middle of an order."""
        for item, data in self.items.items():
            if not isinstance(data.get("price"), (int, float)):
                raise ShopError(f"{self.id}: {item} has no price")
            if f"item.{item}.one" not in self.texts:
                raise ShopError(f"{self.id}: {self.lang}.json has no item.{item}.one")
            for choice, options in data.get("choices", {}).items():
                if not options:
                    raise ShopError(f"{self.id}: {item} has nothing to choose for {choice}")
                for option in options:
                    if option not in self.items and not self.text(f"{choice}.{option}.one"):
                        raise ShopError(f"{self.id}: {self.lang}.json has no {choice}.{option}.one")
            for other in data.get("includes", []):
                if other not in self.items:
                    raise ShopError(f"{self.id}: {item} includes {other}, which isn't sold")
            for thing in list(data.get("extras", {})) + data.get("without", []):
                if not self.text(f"ingredient.{thing}"):
                    raise ShopError(f"{self.id}: {self.lang}.json has no ingredient.{thing}")
        for key, text in self.texts.items():
            if key.startswith("either."):
                for item in key[len("either."):].split("+"):
                    if item not in self.items:
                        raise ShopError(f"{self.id}: {key} names {item}, which isn't sold")

    def text(self, key, default=""):
        return self.texts.get(key, default)

    def choices(self, item):
        return self.items[item].get("choices", {})

    def nearest(self, item, num):
        """The box that comes closest to a number there is no box for. A few ("two nuggets") means boxes."""
        sizes = [int(o) for o in self.choices(item)[self.items[item]["counted_by"]]]
        return str(min(sizes, key=lambda s: (abs(s - num), -s))) if num > min(sizes) / 2 else None

    def ingredients(self, item):
        """What can be left out of an item or added to it."""
        return self.items[item].get("without", []) + list(self.items[item].get("extras", {}))

    def names(self):
        """Everything that can be said: (kind, value, [names])."""
        for item in self.items:
            # "{n} burgers au poulet" holds the plural: words that bend inside
            many = re.sub(r"{\w+}", " ", self.text(f"item.{item}.many"))
            said = phrases(self.text(f"item.{item}.said")) + [self.name(item)] + ([many] if many.strip() else [])
            yield "item", (item,), said
        for key, text in self.texts.items():           # "chicken" can be the burger or the nuggets
            if key.startswith("either."):
                yield "item", tuple(key[len("either."):].split("+")), phrases(text)
        seen = set()
        for item in self.items:
            for choice, options in self.choices(item).items():
                for option in options:
                    if option in self.items or (choice, option) in seen:
                        continue
                    seen.add((choice, option))
                    forms = [text for key, text in self.texts.items()
                             if re.search(rf"(^|[.]){choice}[.]{option}[.](one|many|ask)$", key)]
                    yield "option", (choice, option), phrases(self.text(f"{choice}.{option}.said")) + forms
            for thing in list(self.items[item].get("extras", {})) + self.items[item].get("without", []):
                if thing not in seen:
                    seen.add(thing)
                    yield "ingredient", thing, phrases(self.text(f"ingredient.{thing}.said")) + [
                        self.text(f"ingredient.{thing}")]

    def name(self, item):
        """The bare name: "cola"."""
        return self.text(f"item.{item}.name") or self.texts[f"item.{item}.one"]

    def short(self, item):
        """What a person would say in a question: "cheese or chicken?"."""
        return self.text(f"item.{item}.short") or self.name(item)

    def option_name(self, choice, option, many=False, item="", asking=False):
        """"large" as it is said of this item: "ein großes Menü", "eine große Cola", and "groß" in a question."""
        if option in self.items:
            return self.name(option)
        for form in (["ask"] if asking else []) + (["many"] if many else []) + ["one"]:
            for key in (f"item.{item}.{choice}.{option}.{form}", f"{choice}.{option}.{form}"):
                if self.text(key):
                    return self.text(key)
        return ""

    def price(self, line):
        """What one order line costs."""
        item = self.items[line["item"]]
        one = item["price"]
        for choice, option in line["opts"].items():
            one += self.choices(line["item"]).get(choice, {}).get(option, 0)
        for thing in line["extra"]:
            one += item.get("extras", {}).get(thing, 0)
        return one * line["n"]

    def money(self, amount, short=False):
        amount = int(amount) if float(amount).is_integer() else f"{amount:.2f}"
        return ((short and self.text("money.short")) or self.text("money", "{amount}")).replace("{amount}", str(amount))

    # -- pictures --------------------------------------------------------------------

    def picture(self, item, opts=None):
        """(svg, scale) of an item; a small one is drawn smaller."""
        data = self.items[item]
        name, scale = data.get("picture"), 1.0
        for choice, option in (opts or {}).items():
            if option in self.items and choice == data.get("absorbs"):
                name = data.get("pictures", {}).get(option, name)
            name = data.get("pictures", {}).get(option, name)
            scale *= self.data.get("scale", {}).get(f"{choice}.{option}", 1.0)
        for place in (self.path, PICTURES):
            path = place / f"{name}.svg"
            if name and re.fullmatch(r"[\w-]+", name) and path.is_file():
                return path.read_text(encoding="utf-8"), scale
        return None, scale
