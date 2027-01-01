"""The person behind the counter: takes the order, asks when something is missing
or unclear, lets the customer change their mind, and reads the order back.

Text in, text out. It knows nothing of OpenVoiceOS, microphones or screens, so
the same counter can stand in a drive-in, a chat or at the end of a phone line.
One Counter is one customer; `state` is plain JSON.
"""
import json
import random
import re
from pathlib import Path

from .understand import Understanding, pattern, phrases, says

LOCALE = Path(__file__).resolve().parent / "locale"
MISSES = 3           # questions not answered before it is skipped


def load_words(lang):
    return json.loads((LOCALE / lang / "words.json").read_text(encoding="utf-8"))


class Reply:
    """What to say, and what a screen may show with it."""

    def __init__(self):
        self.parts = []
        self.options = []        # [{value, label, item, opts}] to choose between
        self.prompt = ""         # the question alone
        self.over = False        # the conversation has ended
        self.show = "order"      # order, menu or done
        self.mood = None         # "sad" when something can't be had

    @property
    def text(self):
        return " ".join(self.parts)


class Counter:

    def __init__(self, shop, state=None, rng=None, number=None):
        self.shop = shop
        self.words = load_words(shop.lang)
        self.understanding = Understanding(shop, self.words)
        self.rng = rng or random.Random()
        self.number = number or self.rng.randint(1, 99)
        self.state = state or {"lines": [], "asked": None, "closing": False, "focus": None, "next": 1, "last": ""}

    # -- texts -----------------------------------------------------------------------

    def say(self, key, **data):
        text = self.rng.choice(phrases(self.words[f"say.{key}"]))
        for name, value in data.items():
            text = text.replace("{" + name + "}", str(value))
        return text

    def listing(self, things, word="list_and"):
        things = [str(t) for t in things]
        if len(things) < 2:
            return "".join(things)
        return f"{', '.join(things[:-1])} {self.words[word]} {things[-1]}"

    def _number(self, n):
        said = self.words["numbers"].split("|")
        return said[n].split("/")[0] if 1 < n <= 12 else str(n)

    def line_text(self, line, digits=False):
        """"to store cola uden is"."""
        return " ".join(part for part in self.line_parts(line, digits) if part)

    def line_parts(self, line, digits=False):
        """The same in two: what it is, and what it is with and without."""
        many = line["n"] > 1
        if not line.get("item"):
            return self.listing([self.shop.name(i) for i in line["which"]], "list_or"), ""
        item = line["item"]
        text = self.shop.text(f"item.{item}.{'many' if many else 'one'}") or self.shop.text(f"item.{item}.one")
        text = text.replace("{n}", str(line["n"]) if digits else self._number(line["n"]))
        beside = []
        for choice in self.shop.choices(item):
            option = line["opts"].get(choice)
            name = self.shop.option_name(choice, option, many, item) if option else self.shop.text(f"{choice}.none")
            if "{" + choice + "}" in text:
                text = text.replace("{" + choice + "}", name)
            elif option:
                beside.append(name)
        if text.split()[-1] == self.words["line_with"]:          # "a milkshake with" - which isn't known yet
            text = text.strip().rsplit(" ", 1)[0]
        beside += [(self.shop.text("line_extra") or self.words["line_extra"]).replace("{thing}", self.shop.text(f"ingredient.{t}")) for t in line["extra"]]
        rest = []
        if beside:
            rest.append(f"{self.words['line_with']} {self.listing(beside)}")
        if line["without"]:
            rest.append(f"{self.words['line_without']} " + self.listing(
                [self.shop.text(f"ingredient.{t}") for t in line["without"]]))
        text = " ".join(text.split())
        for fix in phrases(self.words.get("fixes")):
            wrong, right = fix.split("=")
            text = text.replace(wrong, right) if text.startswith(wrong) else text
        return text, " ".join(rest)

    def the(self, line):
        item = line["item"]
        return (self.shop.text(f"item.{item}.{'those' if line['n'] > 1 else 'the'}")
                or self.shop.text(f"item.{item}.the") or self.shop.name(item))

    # -- the order -------------------------------------------------------------------

    @property
    def lines(self):
        return self.state["lines"]

    @property
    def total(self):
        return sum(self.shop.price(line) for line in self.lines if line.get("item"))

    def order_text(self):
        return self.listing([self.line_text(line) for line in self.lines])

    def _line(self, line_id):
        return next((line for line in self.lines if line["id"] == line_id), None)

    def _add(self, said):
        line = {"id": self.state["next"], "item": None, "which": None, "n": said["n"], "opts": dict(said["opts"]),
                "extra": list(said["extra"]), "without": list(said["without"]), "narrow": dict(said["narrow"]),
                "offer": said.get("offer")}
        self.state["next"] += 1
        self.lines.append(line)
        if len(said["ids"]) == 1:
            self._settle(line, said["ids"][0])
        else:
            line["which"] = list(said["ids"])
        self.state["focus"] = line["id"]
        return line

    def _settle(self, line, item):
        """It is known what the line is: keep only what fits it."""
        line["item"], line["which"] = item, None
        choices = self.shop.choices(item)
        line["opts"] = {c: o for c, o in line["opts"].items() if o in choices.get(c, {})}
        extra, without = line["extra"], line["without"]
        line["extra"], line["without"] = [], []
        for thing in extra:
            self._ingredient(line, thing, "extra")
        for thing in without:
            self._ingredient(line, thing, "without")

    def _ingredient(self, line, thing, how):
        if line.get("item"):
            known = self.shop.items[line["item"]].get("without", []) if how == "without" else self.shop.ingredients(line["item"])
            if thing not in known:
                self.refused.append(thing)
                return
        other = "without" if how == "extra" else "extra"
        if thing in line[other]:
            line[other].remove(thing)
        if thing not in line[how]:
            line[how].append(thing)

    def _missing(self, line):
        return [c for c in self.shop.choices(line["item"]) if c not in line["opts"]]

    def _merge(self):
        """Two lines of the same thing become one."""
        kept = []
        for line in self.lines:
            same = next((k for k in kept if line["item"] and all(
                k[x] == line[x] for x in ("item", "opts", "without", "extra")) and not self._missing(k)), None)
            if same:
                same["n"] += line["n"]
                if self.state["focus"] == line["id"]:
                    self.state["focus"] = same["id"]
            else:
                kept.append(line)
        self.state["lines"] = kept

    # -- what was said -----------------------------------------------------------------

    def welcome(self, text=""):
        """The first words; an order said with it is taken at once."""
        hello = self.rng.choice(phrases(self.shop.text("welcome")))
        text = self.understanding.normalise(text)
        names = phrases(self.shop.text("names")) + [self.shop.text("title")]
        for name in sorted(names, key=len, reverse=True):          # "open the hot dog stand" orders no hot dog
            text = re.sub(pattern(self.understanding.normalise(name)), " ", text)
        if text.strip() and self.understanding.read(text).lines:
            reply = self.hear(text)
            first = hello.split("!")[0] + "!" if "!" in hello else hello
            reply.parts.insert(0, first)
            return reply
        reply = Reply()
        reply.parts, reply.prompt, reply.show = [hello], hello, "menu"
        self.state["last"] = hello
        return reply

    def _fresh(self):
        """What this sentence does to the order, for _tell."""
        self.refused, self.added, self.changed, self.removed = [], [], [], []
        self.asking = False      # the answer already ends with a question

    def hear(self, text):
        """One sentence from the customer, and the answer to it."""
        self._fresh()
        text = self.understanding.normalise(text)
        reply = Reply()
        if self._about_the_order(text, reply):
            return self._finish(reply)
        done = says(text, phrases(self.words["done"]))
        asked = self.state["asked"] or {}
        understood = True
        refuses = asked.get("kind") in ("which", "choice", "offer") and len(text.split()) < 4 and self._yes_no(text) is False
        if done and not refuses and asked.get("kind") not in ("confirm", "in_meal"):
            self.state["closing"] = True
            text_left = self._without_phrases(text, "done")
            if self.understanding.read(text_left).lines:          # "and a coffee, that's all"
                self._order(text_left, reply)
        else:
            understood = self._parts(text, reply)
        if reply.over:
            return self._finish(reply)
        self._merge()
        self._tell(reply)
        if not understood and not reply.parts:
            reply.parts.append(self.say("unclear"))
            self._missed(reply)
        elif understood and self.state["asked"]:
            self.state["asked"]["misses"] = 0
        self._ask(reply)
        return self._finish(reply)

    def tap(self, value):
        """A picture on the screen was touched: "line:choice:option"."""
        self._fresh()
        line_id, choice, option = (str(value).split(":") + ["", ""])[:3]
        line = self._line(int(line_id)) if line_id.isdigit() else None
        if not line:
            return None
        if choice == "which" and option in (line["which"] or []):
            self._settle(line, option)
        elif line["item"] and option in self.shop.choices(line["item"]).get(choice, {}):
            line["opts"][choice] = option
        else:
            return None
        self.changed_by_answer(line)
        reply = Reply()
        self._merge()
        self._tell(reply)
        self._ask(reply)
        return self._finish(reply)

    def _finish(self, reply):
        text = reply.text
        reply.parts = [re.sub(r"(^|[.!?] )(\w)", lambda m: m.group(1) + m.group(2).upper(), text)] if text else []
        self.state["last"] = reply.text
        return reply

    def _without_phrases(self, text, key):
        for phrase in sorted(phrases(self.words[key]), key=len, reverse=True):
            text = re.sub(pattern(phrase.lstrip("=")), ",", text)
        return text

    def _about_the_order(self, text, reply):
        """Questions that change nothing; the open question is asked again afterwards."""
        words = self.words

        def heard(key):
            return says(text, phrases(words[key]))

        if heard("again"):
            reply.parts.append(self.state["last"])
            self._ask(Reply(), again=True, into=reply)
            return True
        if heard("cancel"):
            self.state.update(lines=[], asked=None, closing=False, focus=None)
            reply.parts.append(self.say("cancelled"))
            reply.over = True
            return True
        if heard("restart"):
            self.state.update(lines=[], asked=None, closing=False, focus=None)
            reply.parts += [self.say("restarted"), self.say("what")]
            reply.show = "menu"
            return True
        if heard("allergy"):
            reply.parts.append(self.say("allergy"))
        elif heard("repeat"):
            reply.parts.append(self.say("order", lines=self.order_text(), total=self.shop.money(self.total))
                               if self.lines else self.say("nothing_yet"))
            if (self.state["asked"] or {}).get("kind") == "confirm":
                self.state["asked"] = None
        elif heard("menu"):
            reply.parts.append(self.say("menu", lines=self.listing([self.shop.name(i) for i in self.shop.items])))
            self._ask(reply)
            reply.show = reply.show if reply.options else "menu"
            return True
        elif heard("price") and self._prices(text, reply):
            pass
        elif heard("total"):
            reply.parts.append(self.say("total", total=self.shop.money(self.total))
                               if self.lines else self.say("nothing_yet"))
        else:
            return False
        self._ask(reply)
        return True

    def _prices(self, text, reply):
        said = self.understanding.read(text)
        for line in said.lines:
            for item in line["ids"]:
                whole = {"item": item, "n": 1, "opts": {}, "extra": [], "without": []}
                open_price = False
                for choice, options in self.shop.choices(item).items():
                    whole["opts"][choice] = line["opts"].get(choice) or min(options, key=options.get)
                    open_price = open_price or (choice not in line["opts"] and len(set(options.values())) > 1)
                name = self.shop.name(item) if open_price else self.line_text(
                    dict(whole, opts=dict(line["opts"])))
                reply.parts.append(self.say("price_from" if open_price else "price", item=name,
                                            price=self.shop.money(self.shop.price(whole))))
        return bool(said.lines)

    def _parts(self, text, reply):
        """The sentence in order: what comes after "no, wait" corrects what came before."""
        text = f" {text} "
        cut = []
        for phrase in sorted(phrases(self.words["correction"]), key=len, reverse=True):
            text = re.sub(pattern(phrase), "\n", text)
        for n, part in enumerate(text.split("\n")):
            part = part.strip(" ,")
            if part or n:
                cut.append((part, n > 0))
        understood = False
        for part, corrects in cut:
            if not part:
                understood = understood or corrects
                continue
            understood = self._order(part, reply, corrects) or understood
        return understood

    def _order(self, text, reply, corrects=False):
        words = self.words
        said = self.understanding.read(text, (self.state["asked"] or {}).get("choice"))
        remove = says(text, phrases(words["remove"]))
        instead = corrects or says(text, phrases(words["instead"]))
        change = says(text, phrases(words["change"]))
        asked = self.state["asked"] or {}
        line = self._line(asked.get("line"))
        if line and not said.lines and said.num and self.shop.items.get(line["item"], {}).get("counted_by") == asked.get("choice", ""):
            said.missed = []            # "nine is even better" answers how many
        if remove and said.lines:
            said.missed = []            # "drop the shake, I'm on a diet"
        if said.missed:
            reply.mood = "sad"
            reply.parts.append(self.say("not_on_menu", things=self.listing(said.missed)))
        if remove:
            return self._remove(said)
        if says(text, phrases(words["more"])) and not said.lines and self.lines:
            line = self._focused()
            if line.get("item"):
                line["n"] += said.num or 1
                self.changed.append(line)
                return True
        if not corrects and asked and self._answer(text, said, asked, reply):
            return True
        if said.num and (change or instead) and said.empty and self.lines:       # "make it two"
            self._focused()["n"] = said.num
            self._changed(self._focused())
            return True
        if said.lines and not corrects and self._clears_up(said):
            return True
        if said.lines and (says(text, phrases(words["in_all"])) or change):
            if self._alter(said, says(text, phrases(words["in_all"]))):
                return True
        if said.lines:
            replaced = self._focused() if instead and self.lines else None
            if replaced:
                self.lines.remove(replaced)
                self.added = [line for line in self.added if line is not replaced]
                if not said.lines[0]["counted"]:
                    said.lines[0]["n"] = replaced["n"]
                for choice, option in replaced["opts"].items():
                    said.lines[0]["opts"].setdefault(choice, option)
            for line in said.lines:
                self.added.append(self._add(line))
            self._drink_in_meal(said)
            return True
        if (said.opts or said.extra or said.without) and not said.missed:
            return self._adjust(said)
        return bool(said.missed)

    def _clears_up(self, said):
        """"Nuggets" a little later still answers "chicken burger or nuggets?"."""
        for line in self.lines:
            if line["which"] and len(said.lines) == 1:
                fits = [i for i in said.lines[0]["ids"] if i in line["which"]]
                if len(fits) == 1 and not said.lines[0]["counted"]:
                    line["opts"].update(said.lines[0]["opts"])
                    self._settle(line, fits[0])
                    self.changed_by_answer(line)
                    return True
        return False

    def _focused(self):
        return self._line(self.state["focus"]) or self.lines[-1]

    def _remove(self, said):
        if not said.lines and (said.extra or said.without) and self.lines:
            said.without, said.extra = said.without + said.extra, []      # "take off the onion"
            return self._adjust(said)
        if not self.lines:
            return False
        if said.unknown and not said.lines:         # something wasn't heard: better ask than remove the wrong thing
            return False
        wanted = said.lines or [{"ids": None, "counted": False, "n": 1, "opts": {}}]
        for w in wanted:
            fits = [line for line in reversed(self.lines) if w["ids"] is None or line["item"] in w["ids"]
                    or (line["which"] and set(line["which"]) & set(w["ids"]))]
            exact = [line for line in fits if w["opts"].items() <= line["opts"].items()]
            if w["ids"] is None:
                fits = exact = [self._focused()]
            if not (exact or fits):
                # "drop the ketchup" can be the one on the burger
                burger = next((x for x in reversed(self.lines) if x["item"] and len(w["ids"]) == 1
                               and w["ids"][0] in self.shop.ingredients(x["item"])), None)
                if burger:
                    self._ingredient(burger, w["ids"][0], "without")
                    self._changed(burger)
                continue
            line = (exact or fits)[0]
            if w["counted"] and w["n"] < line["n"]:
                line["n"] -= w["n"]
                self.removed.append(dict(line, n=w["n"]))
            else:
                self.lines.remove(line)
                self.removed.append(line)
        if not self.removed and not self.changed:
            self.refused.append(None)
        self.state["focus"] = self.lines[-1]["id"] if self.lines else None
        return True

    def _alter(self, said, in_all):
        """"Two colas in all", "make the cola large": something already ordered."""
        hit = False
        for w in list(said.lines):
            line = next((x for x in reversed(self.lines) if x["item"] in w["ids"]), None)
            if not line:
                continue
            if w["counted"]:
                line["n"] = w["n"]
            line["opts"].update({c: o for c, o in w["opts"].items() if o in self.shop.choices(line["item"]).get(c, {})})
            for how in ("extra", "without"):
                for thing in w[how]:
                    self._ingredient(line, thing, how)
            self.changed.append(line)
            self.state["focus"] = line["id"]
            said.lines.remove(w)
            hit = True
        for w in said.lines if hit else []:
            self.added.append(self._add(w))
        return hit

    def _adjust(self, said):
        """"Make it large", "no onion": about the thing just ordered, or the last one it fits."""
        if not self.lines:
            return False
        order = [self._focused()] + list(reversed(self.lines))
        hit = False
        for choice, option in said.opts.items():
            line = next((x for x in order if x["item"] and option in self.shop.choices(x["item"]).get(choice, {})), None)
            if line:
                line["opts"][choice] = option
                self._changed(line)
                hit = True
        for how in ("extra", "without"):
            for thing in getattr(said, how):
                line = next((x for x in order if x["item"] and thing in self.shop.ingredients(x["item"])), None)
                if line:
                    self._ingredient(line, thing, how)
                    self._changed(line)
                else:
                    self.refused.append(thing)
                hit = True
        return hit

    def _changed(self, line):
        if line not in self.added and line not in self.changed:
            self.changed.append(line)
        self.state["focus"] = line["id"]

    def _drink_in_meal(self, said):
        """"A meal and two colas": is one of the colas the meal's drink?"""
        for meal in self.added:
            if not meal["item"] or not self.shop.items[meal["item"]].get("absorbs"):
                continue
            for choice in self._missing(meal):
                for line in self.added:
                    if line is not meal and line["item"] in self.shop.choices(meal["item"])[choice]:
                        meal["maybe"] = {"choice": choice, "line": line["id"]}
                        return

    # -- answers to our own questions ------------------------------------------------------

    def _pick(self, text, options, said):
        """"The second one", "the last one", "you choose", or the short name from the question."""
        for option in options:
            if option in self.shop.items and says(text, [self.understanding.normalise(self.shop.short(option))]):
                said.extra = []           # "cheese" is the burger here, not more cheese
                return option
        if says(text, phrases(self.words["any"])):
            return options[0]
        if says(text, phrases(self.words["last"])):
            return options[-1]
        for n, said in enumerate(self.words["ordinals"].split("|")):
            if n < len(options) and says(text, said.split("/")):
                return options[n]
        return None

    def _yes_no(self, text):
        first = text.replace(",", " ").split()[:1]
        if first and first[0] in phrases(self.words["no"]) or says(text, phrases(self.words["no"])):
            return False
        if first and first[0] in phrases(self.words["yes"]) or says(text, phrases(self.words["yes"])):
            return True
        return None

    def _answer(self, text, said, asked, reply):
        kind, line = asked["kind"], self._line(asked.get("line"))
        yes = None if not said.empty else self._yes_no(text)
        if kind == "confirm":
            if yes:
                reply.parts.append(self.say("done", number=self.number, goodbye=self.shop.text("goodbye")))
                reply.over, reply.show = True, "done"
                return True
            if yes is False or (not said.empty):
                self.state["closing"] = False
                self.state["asked"] = None
                if said.empty:
                    reply.parts.append(self.say("what_wrong"))
                    self.state["asked"], self.asking = {"kind": "wrong", "misses": 0}, True
                    return True
            return False
        if kind in ("more", "wrong"):
            if yes:
                reply.parts.append(self.say("what"))
                self.state["asked"], self.asking = {"kind": "wrong", "misses": 0}, True
                return True
            return False
        if not line:
            return False
        if kind == "in_meal":
            maybe = line.pop("maybe", None) if yes is not None else None
            if not maybe:
                return False
            drink = self._line(maybe["line"])
            if yes and drink:
                line["opts"][maybe["choice"]] = drink["item"]
                if drink["n"] > line["n"]:
                    drink["n"] -= line["n"]
                else:
                    self.lines.remove(drink)
                self.changed_by_answer(line)
            return True
        if kind == "which":
            options = line["which"]
            picked = [i for w in said.lines for i in w["ids"] if i in options]
            if said.lines and not picked:
                if self._group(options) and len(said.lines) == 1:   # "something to drink" - "a coffee"
                    self.lines.remove(line)
                    self.added.append(self._add(said.lines[0]))
                    return True
                return False
            if not picked:
                one = self._pick(text, options, said)
                picked = [one] if one else []
            if not picked and yes is False:
                self.lines.remove(line)
                self.removed.append(line)
                return True
            if not picked or len(picked) == len(options):
                return False
            if said.lines:
                line["opts"].update(said.lines[0]["opts"])
                for how in ("extra", "without"):
                    line[how] += said.lines[0][how]
                if said.lines[0]["counted"]:
                    line["n"] = said.lines[0]["n"]
                line["offer"] = said.lines[0].get("offer")
            if len(picked) > 1 and len(said.lines) == len(picked):      # "one of each": each on its own line
                line["n"] = said.lines[0]["n"]
                for w in said.lines[1:]:
                    self.changed_by_answer(self._add(w))
                picked = picked[:1]
            if len(picked) == 1:
                self._settle(line, picked[0])
            else:
                line["which"] = picked
            self.changed_by_answer(line)
            return True
        if kind == "offer" and yes is not None and said.num is None:          # "no, twelve" says more than no
            if yes:
                line["opts"][asked["choice"]] = line["offer"]["offer"]
            line["offer"] = None
            self.changed_by_answer(line)
            return True
        return self._answer_choice(text, said, line, asked["choice"])

    def _group(self, options):
        """The shop's own question for a wide wish: "something to drink" -> "What would you like to drink"."""
        return self.shop.text("ask.either." + "+".join(options))

    def _answer_choice(self, text, said, line, choice):
        every = self.shop.choices(line["item"])[choice]
        options = [o for o in every if o in line["narrow"].get(choice, every)]
        if said.lines:
            fits = [[i for i in w["ids"] if i in every] for w in said.lines]
            if all(fits):
                if line["n"] == sum(w["n"] for w in said.lines) and len(said.lines) > 1:
                    self._split(line, choice, [(w["n"], f[0]) for w, f in zip(said.lines, fits)])
                    return True
                if len(fits) == 1 and len(fits[0]) == 1:
                    line["opts"][choice] = fits[0][0]
                    for c, o in said.lines[0]["opts"].items():
                        if o in self.shop.choices(line["item"]).get(c, {}):
                            line["opts"].setdefault(c, o)
                    self.changed_by_answer(line)
                    return True
                if len(fits) == 1 and len(fits[0]) < len(options):
                    line["narrow"][choice] = fits[0]
                    return True
                return False
            w = said.lines[0]
            heard = {**dict(o for options in w["spare"] for o in options), **w["opts"]}
            other = next((c for c in self._missing(line) if c != choice and len(w["ids"]) == 1
                          and w["ids"][0] in self.shop.choices(line["item"])[c]), None)
            if len(said.lines) == 1 and other and heard.get(choice) in every and not w["counted"]:     # "large, with cola"
                line["opts"].update({choice: heard[choice], other: w["ids"][0]})
                self.changed_by_answer(line)
                return True
            if heard.get(choice) in every and not any(choice in self.shop.choices(i) for i in w["ids"]):
                line["opts"][choice] = heard[choice]                    # "small, and some chicken"
                self.changed_by_answer(line)
                for extra in said.lines:
                    self.added.append(self._add(extra))
                return True
            if len(said.lines) == 1 and line["item"] in w["ids"] and choice in w["opts"]:    # "a large cola"
                line["opts"].update({c: o for c, o in w["opts"].items() if o in self.shop.choices(line["item"]).get(c, {})})
                self.changed_by_answer(line)
                return True
            return False
        option = said.opts.get(choice) or (str(said.num) if str(said.num) in every else None) \
            or self._pick(text, options, said)
        if not option and said.num and self.shop.items[line["item"]].get("counted_by") == choice:
            offer = self.shop.nearest(line["item"], said.num)
            if offer:
                line["offer"] = {"choice": choice, "asked": said.num, "offer": offer}
                return True
        if not option:
            return False
        for c, o in {**said.opts, choice: option}.items():
            if o in self.shop.choices(line["item"]).get(c, {}):
                line["opts"][c] = o
        for how in ("extra", "without"):
            for thing in getattr(said, how):
                self._ingredient(line, thing, how)
        self.changed_by_answer(line)
        return True

    def _split(self, line, choice, parts):
        """Two meals, "one with cola and one with water"."""
        at = self.lines.index(line)
        new = []
        for n, option in parts:
            one = json.loads(json.dumps(line))
            one.update(id=self.state["next"], n=n)
            one["opts"][choice] = option
            self.state["next"] += 1
            new.append(one)
            self.changed_by_answer(one)
        self.lines[at:at + 1] = new

    def changed_by_answer(self, line):
        """An answered question: the line is read back once it is complete."""
        self.state["focus"] = line["id"]
        if line not in self.added:
            self.added.append(line)

    # -- what to say -------------------------------------------------------------------------

    def _tell(self, reply):
        """What was understood, so a mistake is heard at once."""
        here = [line["id"] for line in self.lines]
        added = [line for line in self.added if line["id"] in here and line["item"] and not self._missing(line)]
        changed = [line for line in self.changed if line["id"] in here and line not in added and line["item"]
                   and not self._missing(line)]
        if self.removed:
            reply.parts.append(self.say("removed", lines=self.listing([self.line_text(x) for x in self.removed])))
        if changed:
            reply.parts.append(self.say("changed", lines=self.listing([self.line_text(x) for x in changed])))
        if added and not self.state["closing"]:
            reply.parts.append(self.say("added", lines=self.listing([self.line_text(x) for x in added])))
        for thing in self.refused:
            reply.parts.append(self.say("not_in_order") if thing is None else self.say(
                "not_possible", thing=self.shop.text(f"ingredient.{thing}")))

    def _missed(self, reply):
        asked = self.state["asked"]
        if not asked:
            return
        asked["misses"] = asked.get("misses", 0) + 1
        line = self._line(asked.get("line"))
        if asked["misses"] >= MISSES and line:
            self.lines.remove(line)
            reply.parts.append(self.say("skipped"))
            self.state["asked"] = None

    def _ask(self, reply, again=False, into=None):
        """The next question: the first thing that is missing, else "anything else?"."""
        before = self.state["asked"] or {}
        asked, text = None, ""
        # what it is comes before which size it is
        for line in sorted(self.lines, key=lambda x: not x["which"]):
            if line.get("maybe") and not self._line(line["maybe"]["line"]):
                line.pop("maybe")
            if line["which"]:
                asked = {"kind": "which", "line": line["id"]}
                # "chicken or nuggets?" sounds odd; short names are for longer lists
                name = self.shop.short if len(line["which"]) > 2 else self.shop.name
                names = self.listing([name(i) for i in line["which"]], "list_or")
                group = self._group(line["which"])
                text = group.replace("{options}", names) if group else self.say("which", options=names)
                reply.options = [{"value": f"{line['id']}:which:{i}", "label": self.shop.name(i), "item": i, "opts": {}}
                                 for i in line["which"]]
            elif self._missing(line):
                choice = self._missing(line)[0]
                if line.get("maybe", {}).get("choice") == choice:
                    drink = self._line(line["maybe"]["line"])
                    asked = {"kind": "in_meal", "line": line["id"]}
                    text = self.say("in_meal_many" if drink["n"] > 1 else "in_meal", the=self.the(line),
                                    item=self.the(drink))
                else:
                    offer = line.get("offer") if (line.get("offer") or {}).get("choice") == choice else None
                    asked = {"kind": "offer" if offer else "choice", "line": line["id"], "choice": choice}
                    every = self.shop.choices(line["item"])[choice]
                    options = [o for o in every if o in line["narrow"].get(choice, every)]
                    names = [self.shop.option_name(choice, o, line["n"] > 1, line["item"], True) for o in options]
                    text = self.shop.text(f"ask.{choice}").replace("{the}", self.the(line)).replace(
                        "{options}", self.listing([self.shop.short(o) if o in self.shop.items else name
                                                   for o, name in zip(options, names)], "list_or"))
                    if offer:
                        text = self.say("offer", asked=offer["asked"], item=self.shop.name(line["item"]),
                                        options=self.listing(names), offer=offer["offer"])
                        reply.mood = "sad" if before.get("kind") != "offer" else reply.mood
                    reply.options = [{"value": f"{line['id']}:{choice}:{o}", "label": name,
                                      "item": o if o in self.shop.items else line["item"],
                                      "opts": {} if o in self.shop.items else {**line["opts"], choice: o}}
                                     for o, name in zip(options, names)]
            if asked:
                self.state["focus"] = line["id"]
                break
        if not asked:
            if self.asking:
                asked = before
            elif self.state["closing"] and self.lines:
                asked = {"kind": "confirm"}
                text = self.say("confirm", lines=self.order_text(), total=self.shop.money(self.total))
            else:
                self.state["closing"] = False
                asked = {"kind": "more"} if self.lines else {"kind": "wrong"}
                text = self.say("more" if self.lines else "what")
        same = all(before.get(k) == asked.get(k) for k in ("kind", "line", "choice"))
        asked["misses"] = before.get("misses", 0) if same else 0
        self.state["asked"] = asked
        reply.prompt = text
        if into is not None:                    # said again: the words are there, only the pictures are missing
            into.options, into.prompt = reply.options, text
        elif text:
            reply.parts.append(text)
