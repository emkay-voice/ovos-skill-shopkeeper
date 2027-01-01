"""Whole conversations."""
import json
import re
from pathlib import Path

import pytest

from ovos_skill_shopkeeper.counter import LOCALE, Counter, load_words
from ovos_skill_shopkeeper.shop import SHOPS, Shop, ShopError, every

from test_understand import short


def order(c):
    return ", ".join(short(line) for line in c.lines)


def talk(c, *said):
    for sentence in said:
        reply = c.hear(sentence)
    return reply


def test_from_hello_to_done(counter):
    c = counter()
    assert "velkommen" in c.welcome().text
    assert "mellem eller stor" in talk(c, "en cheeseburgermenu med cola").text
    assert "Ellers" in talk(c, "stor").text or c.state["asked"]["kind"] == "more"
    reply = talk(c, "det var det")
    assert "en stor cheeseburgermenu med cola" in reply.text and "92 kroner" in reply.text and not reply.over
    reply = talk(c, "ja")
    assert reply.over and "nummer 7" in reply.text and "demo" in reply.text


def test_in_doubt_it_asks_and_offers_pictures(counter):
    c = counter()
    reply = talk(c, "en kylling")
    assert reply.text.endswith("Mener du kyllingeburger eller nuggets?")
    assert [o["item"] for o in reply.options] == ["chicken_burger", "nuggets"]
    talk(c, "nuggets", "ni")
    assert order(c) == "1 nuggets 9"


@pytest.mark.parametrize("answer, item", [("den første", "hamburger"), ("nummer to", "cheeseburger"), ("den sidste", "veggie_burger"),
                                          ("kyllingeburger", "chicken_burger"), ("den med kylling", "chicken_burger"), ("cheese", "cheeseburger"), ("vegetar", "veggie_burger")])
def test_ways_to_choose(counter, answer, item):
    c = counter()
    talk(c, "en burger", answer)
    assert c.lines[0]["item"] == item


def test_short_answers_in_english(counter):
    for answer, item in (("cheese", "cheeseburger"), ("chicken please", "chicken_burger"), ("the veggie one", "veggie_burger")):
        c = counter("en-US")
        talk(c, "a burger", answer)
        assert c.lines[0]["item"] == item
        c = counter("en-US")
        talk(c, "a large meal", answer)
        assert c.lines[0]["opts"]["main"] == item


def test_the_order_is_repeated_at_any_time_and_changes_nothing(counter):
    c = counter()
    talk(c, "to store cola", "en milkshake")
    before = order(c)
    reply = talk(c, "hvad har jeg bestilt")
    assert "to store cola" in reply.text and order(c) == before
    assert "Hvilken smag" in reply.text and len(reply.options) == 3      # the open question comes again
    assert talk(c, "chokolade") and "chocolate" in order(c)


def test_what_did_you_say_repeats_only_the_last(counter):
    c = counter()
    first = talk(c, "en cola")
    again = talk(c, "hvad sagde du")
    assert again.text == first.text and len(again.options) == 3


def test_nothing_to_repeat(counter):
    assert "ikke bestilt noget" in talk(counter(), "hvad har jeg bestilt").text


def test_second_thoughts(counter):
    c = counter()
    talk(c, "en stor cola, nej vent, en lille appelsinvand")
    assert order(c) == "1 orange_soda small"
    talk(c, "gør den stor")
    assert order(c) == "1 orange_soda large"
    talk(c, "en til")
    assert order(c) == "2 orange_soda large"
    talk(c, "drop en appelsinvand")
    assert order(c) == "1 orange_soda large"
    talk(c, "fjern appelsinvanden")
    assert order(c) == ""


def test_how_many_after_all(counter):
    c = counter("en-US")
    talk(c, "a strawberry milkshake, please", "Make that two.")
    assert order(c) == "2 milkshake strawberry"
    talk(c, "let's say three")
    assert order(c) == "3 milkshake strawberry"
    talk(c, "remove one of the milkshakes")
    assert order(c) == "2 milkshake strawberry"
    reply = talk(c, "take off the milkshakes, I'm on a diet")
    assert order(c) == "" and "diet" not in reply.text
    c = counter()
    talk(c, "en jordbær milkshake", "gør det til to")
    assert order(c) == "2 milkshake strawberry"
    talk(c, "fjern den ene milkshake")
    assert order(c) == "1 milkshake strawberry"
    talk(c, "to i stedet", "ketchup", "og drop ketchuppen, det har jeg derhjemme")
    assert order(c) == "2 milkshake strawberry"


def test_in_all(counter):
    c = counter()
    talk(c, "en stor cola", "to cola i alt")
    assert order(c) == "2 cola large"


def test_the_drink_in_the_meal(counter):
    c = counter()
    reply = talk(c, "en stor cheeseburgermenu og to små cola")
    assert "en af colaerne" in reply.text
    talk(c, "ja")
    assert order(c) == "1 meal cheeseburger cola large, 1 cola small"
    c = counter()
    talk(c, "en stor cheeseburgermenu og to små cola", "nej", "vand")
    assert order(c) == "1 meal cheeseburger large water, 2 cola small"


def test_two_meals_with_different_drinks(counter):
    c = counter()
    talk(c, "to store cheeseburgermenuer", "en med cola og en med vand")
    assert order(c) == "1 meal cheeseburger cola large, 1 meal cheeseburger large water"


def test_an_answer_and_one_more_thing(counter):
    c = counter("en-US")
    reply = talk(c, "a cola", "small please, and some chicken")
    assert "A small cola." in reply.text and "chicken burger or nuggets" in reply.text
    talk(c, "nuggets", "nine", "no wait, make it two")
    assert order(c) == "1 cola small, 2 nuggets 9"


@pytest.mark.parametrize("lang, shop, wish, asks, count", [
    ("da-DK", "burger-bar", "noget at drikke til", "du drikke", 4), ("da-DK", "burger-bar", "ja, noget at drikke tak", "du drikke", 4),
    ("da-DK", "burger-bar", "jeg skal også have noget at drikke til maden", "du drikke", 4),
    ("da-DK", "burger-bar", "noget dyp", "Hvilken dip", 4), ("da-DK", "burger-bar", "noget dyppelse", "Hvilken dip", 4),
    ("da-DK", "burger-bar", "noget dip til pommes fritterne", "Hvilken dip", 4), ("da-DK", "burger-bar", "og noget at dyppe i", "Hvilken dip", 4),
    ("da-DK", "burger-bar", "noget sødt", "dessert", 2), ("da-DK", "hotdog-stand", "noget at drikke til", "du drikke", 3),
    ("da-DK", "hotdog-stand", "en dip", "Hvilken dip", 3), ("en-US", "burger-bar", "something to drink", "to drink", 4),
    ("en-US", "burger-bar", "yes, a drink with that", "to drink", 4), ("en-US", "burger-bar", "some dip for the fries", "Which dip", 4),
    ("en-US", "burger-bar", "a dessert", "dessert", 2), ("en-US", "hotdog-stand", "something to drink please", "to drink", 3),
])
def test_wide_wishes(counter, lang, shop, wish, asks, count):
    """Said after "anything else?", when fries are already ordered."""
    c = counter(lang, shop)
    talk(c, "store pommes frites" if lang == "da-DK" else "large fries")
    reply = talk(c, wish)
    assert asks in reply.text and len(reply.options) == count
    assert len(c.lines) == 2                      # the fries, and what is being asked about
    talk(c, "den første" if lang == "da-DK" else "the first one")
    assert c.lines[1]["item"]


def test_a_wish_can_end_elsewhere(counter):
    c = counter()
    talk(c, "noget at drikke", "en kaffe")
    assert order(c) == "1 coffee"


def test_ketchup_on_the_side_and_on_the_burger(counter):
    c = counter()
    talk(c, "små pommes frites med ketchup")
    assert order(c) == "1 fries small, 1 ketchup"
    c = counter()
    talk(c, "en hamburger med ekstra ketchup", "drop ketchuppen")
    assert order(c) == "1 hamburger -ketchup"
    c = counter()
    talk(c, "to dip", "ketchup og mayo")
    assert order(c) == "1 ketchup, 1 mayo"
    c = counter(shop="hotdog-stand")
    talk(c, "en fransk hotdog", "ketchup", "en hotdog med det hele og remoulade", "remoulade til pommes fritterne")
    assert order(c).startswith("1 french_hot_dog ketchup_dressing, 1 hot_dog everything")


def test_an_unknown_word_never_removes_anything(counter):
    c = counter()
    talk(c, "en vand", "drop blomsterne")
    assert order(c) == "1 water"


def test_something_to_eat_shows_the_menu(counter):
    assert talk(counter(), "noget at spise").show == "menu"


@pytest.mark.parametrize("said, offer", [("eight nuggets", "9"), ("seven nuggets", "6"), ("ten nuggets", "9"), ("25 nuggets", "12"),
                                         ("nuggets, eight of them", "9")])
def test_a_box_there_is_not(counter, said, offer):
    c = counter("en-US")
    reply = talk(c, said)
    assert "sorry" in reply.text and "6, 9 and 12" in reply.text and f"Would {offer} be okay?" in reply.text
    assert reply.mood == "sad" and len(reply.options) == 3
    assert talk(c, "yes please").mood is None and order(c) == f"1 nuggets {offer}"


def test_the_offer_can_be_turned_down(counter):
    for answer, wanted in (("no, twelve", "12"), ("twelve please", "12"), ("nine is even better", "9")):
        c = counter("en-US")
        reply = talk(c, "some chicken", "Nuggets. Eight of them, please.", answer)
        assert "sorry" not in reply.text.lower() and reply.mood is None
        assert order(c) == f"1 nuggets {wanted}"
    c = counter()
    assert "Må det være 9?" in talk(c, "nuggets", "otte").text
    assert "Hvor mange nuggets" in talk(c, "nej").text
    talk(c, "seks")
    assert order(c) == "1 nuggets 6"


def test_two_nuggets_are_two_boxes(counter):
    c = counter("en-US")
    talk(c, "two nuggets", "nine")
    assert order(c) == "2 nuggets 9"


def test_not_on_the_menu(counter):
    c = counter()
    reply = talk(c, "en pizza og en kaffe")
    assert reply.text.startswith("Pizza har vi desværre ikke") and reply.mood == "sad" and order(c) == "1 coffee"


def test_allergy_is_never_guessed(counter):
    for said in ("er der gluten i burgeren", "jeg er allergisk over for nødder"):
        c = counter()
        reply = talk(c, said)
        assert "Spørg personalet" in reply.text and not c.lines
    assert "ask the staff" in talk(counter("en-US"), "are there nuts in the ice cream").text


def test_it_gives_up_a_question_after_three_tries(counter):
    c = counter()
    reply = talk(c, "en burger", "blub", "blub", "blub")
    assert "springer vi over" in reply.text and not c.lines


def test_no_at_the_end_lets_you_change(counter):
    c = counter()
    reply = talk(c, "en stor cola", "nej tak", "nej")
    assert reply.text == "Hvad skal jeg rette?"
    talk(c, "den skal være lille")
    assert order(c) == "1 cola small" and not talk(c, "nej").over and talk(c, "ja").over


def test_yes_and_one_more_thing_is_not_done(counter):
    c = counter()
    reply = talk(c, "en vand", "det var det", "ja, og en kaffe")
    assert not reply.over and order(c) == "1 water, 1 coffee"


def test_done_with_a_question_open(counter):
    c = counter()
    reply = talk(c, "en cola", "det var det")
    assert "lille, mellem eller stor" in reply.text
    assert "Er det rigtigt" in talk(c, "stor").text


def test_prices(counter):
    c = counter()
    assert "26 kroner" in talk(c, "hvad koster en stor cola").text and not c.lines
    assert "fra 18 kroner" in talk(c, "hvad koster en cola").text
    talk(c, "en stor cola")
    assert "26 kroner" in talk(c, "hvad bliver det").text


def test_cancel(counter):
    c = counter()
    assert talk(c, "en cola", "glem det hele").over and not c.lines


def test_order_said_with_the_hello(counter):
    c = counter()
    reply = c.welcome("jeg vil gerne bestille en burger")
    assert "velkommen" in reply.text and "Mener du" in reply.text


def test_taps(counter):
    c = counter()
    reply = talk(c, "en burger")
    c.tap(reply.options[1]["value"])
    assert order(c) == "1 cheeseburger"
    reply = talk(c, "en cola")
    c.tap(reply.options[2]["value"])
    assert order(c) == "1 cheeseburger, 1 cola large"
    for odd in (None, "", "99:size:large", "1:size:huge", "x:y:z"):
        assert c.tap(odd) is None


def test_the_state_is_plain_json(counter):
    c = counter()
    talk(c, "en stor cheeseburgermenu og to små cola")
    other = Counter(c.shop, state=json.loads(json.dumps(c.state)), number=7)
    talk(other, "ja")
    assert order(other) == "1 meal cheeseburger cola large, 1 cola small"


def test_hot_dog_stand_is_only_data(counter):
    c = counter(shop="hotdog-stand")
    talk(c, "to hotdogs med det hele og en fransk hotdog", "hvidløg", "en ristet pølse uden brød")
    assert order(c) == "2 hot_dog everything, 1 french_hot_dog garlic, 1 sausage grilled -bread"
    c = counter("en-US", "hotdog-stand")
    talk(c, "a hot dog with everything and a grilled sausage without bread", "something to drink", "the last one")
    assert order(c) == "1 hot_dog everything, 1 sausage grilled -bread, 1 water"


LANGS = [p.name for p in sorted(Path(LOCALE).iterdir())]
#: forms one language needs and another does not
FORMS = r"[.](said|many|the|those|one|short|ask)$|^item[.]\w+[.](size|pieces|style|kind|dressing|flavour)[.]"


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("shop", every())
def test_shops_are_whole(shop, lang):
    s, english = Shop(SHOPS / shop, lang), Shop(SHOPS / shop, "en-US")
    assert s.lang == lang
    for item in s.items:
        assert s.picture(item)[0], f"{item} has no picture"
        for name in s.items[item].get("pictures", {}):
            assert s.picture(item, {"x": name})[0]
        for choice in s.choices(item):
            assert "{options}" in s.text(f"ask.{choice}")
    keys = [{k for k in x.texts if not re.search(FORMS, k)} - {"split"} for x in (s, english)]
    assert keys[0] == keys[1]
    for key in keys[0]:                     # the same {fields}, except those a language can do without
        fields = [set(re.findall(r"{(\w+)}", x.texts[key])) for x in (s, english)]
        assert fields[0] <= fields[1] | {"the"}, key


def test_a_shop_with_a_mistake_says_what(tmp_path):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "shop.json").write_text('{"items": {"bun": {"price": 1}}}')
    (tmp_path / "x" / "en-US.json").write_text("{}")
    with pytest.raises(ShopError, match="item.bun.one"):
        Shop(tmp_path / "x", "en-US")


@pytest.mark.parametrize("lang", LANGS)
def test_every_language_has_the_same_words(lang):
    words, english = load_words(lang), load_words("en-US")
    assert set(words) - {"fixes"} == set(english) - {"fixes"}
    for key in words:
        if key.startswith("say."):
            fields = [set(re.findall(r"{(\w+)}", w[key])) for w in (words, english)]
            assert fields[0] <= fields[1] | {"the", "item"}, key
    assert len(words["numbers"].split("|")) == 21
