"""Whole conversations."""
import json

import pytest

from ovos_skill_shopkeeper.counter import Counter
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
    assert reply.text.endswith("Mener du kylling eller nuggets?")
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
    assert "A small cola." in reply.text and "chicken or nuggets" in reply.text
    talk(c, "nuggets", "nine", "no wait, make it two")
    assert order(c) == "1 cola small, 2 nuggets 9"


def test_not_on_the_menu(counter):
    c = counter()
    reply = talk(c, "en pizza og en kaffe")
    assert reply.text.startswith("Pizza har vi desværre ikke") and order(c) == "1 coffee"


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


@pytest.mark.parametrize("shop", every())
def test_shops_are_whole(shop):
    import re
    texts = {}
    for lang in ("da-DK", "en-US"):
        s = Shop(SHOPS / shop, lang)
        texts[lang] = {k for k in s.texts if not re.search(r"[.](said|many|the|those|one|short)$", k)}
        for item in s.items:
            assert s.picture(item)[0], f"{item} has no picture"
            for name in s.items[item].get("pictures", {}):
                assert s.picture(item, {"x": name})[0]
            for choice in s.choices(item):
                assert "{options}" in s.text(f"ask.{choice}")
    assert texts["da-DK"] - {"split"} == texts["en-US"] - {"split"}


def test_a_shop_with_a_mistake_says_what(tmp_path):
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "shop.json").write_text('{"items": {"bun": {"price": 1}}}')
    (tmp_path / "x" / "en-US.json").write_text("{}")
    with pytest.raises(ShopError, match="item.bun.one"):
        Shop(tmp_path / "x", "en-US")


def test_both_languages_have_the_same_words():
    from ovos_skill_shopkeeper.counter import load_words
    assert set(load_words("da-DK")) == set(load_words("en-US")) - {"fixes"}
