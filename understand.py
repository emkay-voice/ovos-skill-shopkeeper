"""From a sentence to what the customer means: items, how many, sizes, "without onion".

Nothing here is about burgers or about one language. What can be ordered comes
from the shop (shop.py), and how people say "without", "instead" and "two" from
locale/<lang>/words.json. There is no language model, so nothing can be ordered
that isn't on the menu.

The sentence is cut into marks - a number, an item, an option, an ingredient -
and the marks are put together to order lines.
"""
import re
from difflib import SequenceMatcher

LONGEST = 4          # the most words a name on the menu is looked for in
FUZZY = 0.84         # how alike a misheard word must be
FUZZY_LENGTH = 5     # shorter words must be heard right


def phrases(text):
    """"a|b|c" from a language file as a list."""
    return [p.strip() for p in (text or "").split("|") if p.strip()]


def normalise(text, split=()):
    """Lower case, no punctuation (a comma is kept: it separates), compounds cut up."""
    text = re.sub(r"[.!?;:,]+(?=\s|$)", " , ", (text or "").lower())
    text = re.sub(r"[^\w\s,]", " ", text)
    for tail in sorted(split, key=len, reverse=True):
        text = re.sub(rf"\b(\w{{3,}}?){tail}\b", rf"\1 {tail}", text)
    return " ".join(text.split())


def pattern(phrase):
    """A phrase to look for in a sentence, also with a pause in it: "no, wait"."""
    return r"(?<!\S)" + r"(?: ,)* ".join(re.escape(word) for word in phrase.split()) + r"(?!\S)"


def says(text, wanted):
    """Is one of the phrases in the text? "=yes" must be all that is said."""
    bare = " ".join(text.replace(",", " ").split())
    for phrase in wanted:
        if phrase.startswith("="):
            if bare == phrase[1:]:
                return True
        elif f" {phrase} " in f" {bare} ":
            return True
    return False


class Meaning:
    """What one sentence holds."""

    def __init__(self):
        self.lines = []      # [{ids, n, counted, opts, extra, without, narrow}]
        self.opts = {}       # options said without an item: "large, please"
        self.extra = []
        self.without = []
        self.num = None      # a number said without an item
        self.unknown = []    # words that are neither on the menu nor small talk
        self.missed = []     # asked for, but not on the menu

    @property
    def empty(self):
        return not (self.lines or self.opts or self.extra or self.without)


class Understanding:
    """The menu and the language, ready to read sentences with."""

    def __init__(self, shop, words):
        self.shop = shop
        self.words = words
        self.split = phrases(shop.text("split"))
        self.suffixes = phrases(words.get("suffixes"))
        self.numbers = {}
        for n, said in enumerate(words["numbers"].split("|")):
            for word in said.split("/"):
                self.numbers[word.strip()] = n
        self.signs = {}
        for sign in ("and", "with", "without", "extra", "times", "for"):
            for p in phrases(words[sign]):
                self.signs[p.replace(" ", "")] = sign
        self.filler = set(phrases(words["filler"]))
        self.lexicon = {}
        for kind, value, names in shop.names():
            for name in names:
                key = normalise(name, self.split).replace(" ", "").replace(",", "")
                entry = (kind, value)
                if entry not in self.lexicon.setdefault(key, []):
                    self.lexicon[key].append(entry)

    def normalise(self, text):
        return normalise(text, self.split)

    # -- words to marks ----------------------------------------------------------

    def _look_up(self, key):
        if key in self.lexicon:
            return self.lexicon[key]
        for suffix in self.suffixes:
            stem = key[:-len(suffix)]
            if not key.endswith(suffix) or len(stem) < 3:
                continue
            if stem in self.lexicon:
                return self.lexicon[stem]
            if stem[-1] == stem[-2] and stem[:-1] in self.lexicon:       # "ketchuppen"
                return self.lexicon[stem[:-1]]
        return None

    def _alike(self, word):
        """A word that was nearly heard right."""
        if len(word) < FUZZY_LENGTH or word in self.filler:
            return None
        best, score = None, FUZZY
        for key in self.lexicon:
            if abs(len(key) - len(word)) > 2 or len(key) < FUZZY_LENGTH - 1:
                continue
            ratio = SequenceMatcher(None, key, word).ratio()
            if ratio >= score:
                best, score = key, ratio
        return self.lexicon.get(best)

    def marks(self, text):
        tokens = text.split()
        found, i = [], 0
        while i < len(tokens):
            token = tokens[i]
            if token == ",":
                found.append(("and", None))
                i += 1
                continue
            for size in range(min(LONGEST, len(tokens) - i), 0, -1):
                part = tokens[i:i + size]
                if "," in part:
                    continue
                key = "".join(part)
                if key in self.signs and key not in self.lexicon:
                    found.append((self.signs[key], None))
                elif self._look_up(key):
                    found.append(("menu", self._look_up(key)))
                else:
                    continue
                i += size
                break
            else:
                if token in self.numbers or token.isdigit():
                    found.append(("num", self.numbers.get(token, int(token) if token.isdigit() else 1)))
                elif self._alike(token):
                    found.append(("menu", self._alike(token)))
                elif token not in self.filler:
                    found.append(("unknown", token))
                i += 1
        return found

    # -- marks to lines ------------------------------------------------------------

    def read(self, text, asked=None):
        """The meaning of a normalised sentence; `asked` is the choice just asked about."""
        said = Meaning()
        num, times, opts, unknown = None, None, [], []
        mode, apart = None, False         # with/without/extra; an "and" since the last item

        def not_on_menu():
            if num is not None and unknown:
                said.missed.append(" ".join(unknown))
                return True
            return False

        for kind, value in self.marks(text):
            last = said.lines[-1] if said.lines else None
            if kind == "and":
                if not_on_menu():
                    num = None
                unknown, apart = [], True
                mode = None if mode == "for" else mode
            elif kind == "num":
                not_on_menu()
                unknown = []
                if not (mode == "with" and value == 1):        # "a meal with a cola"
                    mode = None
                num = value
            elif kind == "times":
                times, num = num, None
            elif kind in ("with", "without", "extra", "for"):
                mode = kind
            elif kind == "unknown":
                unknown.append(value)
                said.unknown.append(value)
            else:
                items = [v for k, v in value if k == "item"]
                options = [v for k, v in value if k == "option"]
                ingredients = [v for k, v in value if k == "ingredient"]
                answer = [o for o in options if o[0] == asked]
                if answer and num is None:             # "ketchup" answers "which dressing?", it isn't a dip
                    opts.append(answer)
                    continue
                if mode == "for" and last and num is None and items:      # "a dip for the fries": no more fries
                    mode = None
                    continue
                accepts = ingredients and last and not apart and num is None and self._accepts(last, ingredients[0])
                chosen = options and mode != "without" and last and not apart and self._takes(last, options)
                if items and mode == "with" and chosen and num is None:     # "a French hot dog with ketchup"
                    self._give(last, options)
                    unknown = []
                    continue
                if ingredients and not chosen and (mode == "without" or accepts or not items):
                    target = last or {"extra": said.extra, "without": said.without}
                    target["without" if mode == "without" else "extra"].append(ingredients[0])
                    unknown = []
                elif options and not items:
                    if last and not apart and num is None and self._takes(last, options):
                        self._give(last, options)
                    else:
                        opts.append(options)
                elif items:
                    ids = items[0]
                    unknown = []
                    close = last and not apart and num is None and self._is_meal(last)      # "menu cheeseburger coca"
                    if last and (mode == "with" or close) and self._part_of(last, ids):
                        num = None
                        continue
                    if last and not apart and num is None and self._absorb(last, ids):
                        for o in opts:
                            self._give(last, o)
                        opts, mode = [], None
                        continue
                    if last and not last["counted"] and len(last["ids"]) > 1 and self._wide(last["ids"]):
                        said.lines.pop()                    # "to drink, a coffee": the wide wish was only the heading
                    line = {"ids": list(ids), "n": 1, "counted": num is not None, "opts": {},
                            "extra": [], "without": [], "narrow": {}, "spare": list(opts)}
                    if num is not None and not self._pieces(line, num):
                        line["n"] = num
                    if times:
                        line["n"] = times
                    for o in opts:
                        self._give(line, o)
                    said.lines.append(line)
                    num, times, opts, mode, apart = None, None, [], None, False
        if not_on_menu():
            num = None if said.lines else num
        last = said.lines[-1] if said.lines else None
        for o in opts:
            if last and self._takes(last, o):
                self._give(last, o)
            else:
                said.opts.update(dict(o))
        if last and num is not None and not last["counted"]:         # "nuggets, nine of them", "cola, two please"
            if not self._pieces(last, num):
                last["n"] = num
            last["counted"], num = True, None
        said.num = num
        for line in said.lines:
            line["n"] = max(1, min(line["n"], 99))
        return said

    def _accepts(self, line, thing):
        """Can it be had with or without this? Ketchup on a burger can, ketchup on fries is a dip."""
        return any(thing in self.shop.ingredients(i) for i in line["ids"])

    def _takes(self, line, options):
        return any(choice in self.shop.choices(i) and choice not in line["opts"]
                   for i in line["ids"] for choice, _ in options)

    def _give(self, line, options):
        for choice, value in options:
            if any(value in self.shop.choices(i).get(choice, {}) for i in line["ids"]):
                line["opts"][choice] = value

    def _pieces(self, line, num):
        """"Nine nuggets" is one box of nine, not nine boxes."""
        if len(line["ids"]) != 1:
            return False
        choice = self.shop.items[line["ids"][0]].get("counted_by")
        if not choice:
            return False
        if str(num) in self.shop.choices(line["ids"][0])[choice]:
            line["opts"][choice] = str(num)
            return True
        offer = self.shop.nearest(line["ids"][0], num)
        if offer:                                  # eight, where there are boxes of six and nine
            line["offer"] = {"choice": choice, "asked": num, "offer": offer}
        return bool(offer)

    def _wide(self, ids):
        """Something to drink, a dip: the shop has a question of its own for it."""
        return bool(self.shop.text("ask.either." + "+".join(ids)))

    def _is_meal(self, line):
        return len(line["ids"]) == 1 and "absorbs" in self.shop.items[line["ids"][0]]

    def _part_of(self, line, ids):
        """"A meal with cola": the cola is the meal's drink."""
        if len(line["ids"]) != 1:
            return False
        item = line["ids"][0]
        if set(ids) & set(self.shop.items[item].get("includes", [])):
            return True
        for choice, options in self.shop.choices(item).items():
            fits = [i for i in ids if i in options]
            if fits and choice not in line["opts"]:
                if len(fits) == 1:
                    line["opts"][choice] = fits[0]
                else:
                    line["narrow"][choice] = fits
                return True
        return False

    def _absorb(self, line, ids):
        """"Cheeseburger meal": the burger just said is what the meal is made of."""
        if len(ids) != 1:
            return False
        choice = self.shop.items[ids[0]].get("absorbs")
        fits = [i for i in line["ids"] if choice and i in self.shop.choices(ids[0])[choice]]
        if not fits:
            return False
        before = dict(line["opts"])
        line["ids"], line["opts"] = list(ids), {}
        for options in line["spare"]:             # "a large cheeseburger meal": the meal is large
            self._give(line, options)
        self._give(line, list(before.items()))
        if len(fits) == 1:
            line["opts"][choice] = fits[0]
        elif set(fits) != set(self.shop.choices(ids[0])[choice]):
            line["narrow"][choice] = fits
        return True
