"""The skill on a bus: sessions, screen, taps and stop."""
import re
from xml.dom import minidom

from ovos_bus_client.message import Message
from ovos_bus_client.session import Session


def message(text, session="default", kind="utterance"):
    data = {"utterance": text} if kind == "utterance" else {"utterances": [text]}
    return Message("test", {**data, "lang": "en-US"}, {"session": Session(session).serialize()})


def test_an_order(skill):
    skill.handle_order(message("open the drive in"))
    assert skill.said[-1][1] and skill.pages[-1][0] == "SYSTEM_ImageFrame"
    assert skill.can_converse(message("a burger", kind="c"))
    assert skill.converse(message("a burger", kind="c"))
    name, data = skill.pages[-1]
    assert name == "SYSTEM_select" and len(data["items"]) == 4
    assert all(i["image"].startswith("data:image/svg+xml;base64,") for i in data["items"])
    skill.converse(message("the first one", kind="c"))
    assert skill.pages[-1][0] == "SYSTEM_ImageFrame"
    skill.converse(message("that's all", kind="c"))
    skill.converse(message("yes", kind="c"))
    assert skill.said[-1][1] is False and not skill.can_converse(message("x", kind="c"))


def test_two_customers_never_share_an_order(skill):
    skill.handle_order(message("open the drive in", "one"))
    skill.handle_order(message("open the hot dog stand", "two"))
    skill.converse(message("a large cola", "one", "c"))
    skill.converse(message("a water", "two", "c"))
    skill.converse(message("what have I ordered", "one", "c"))
    assert "a large cola" in skill.said[-1][0] and "water" not in skill.said[-1][0]
    skill.converse(message("what have I ordered", "two", "c"))
    assert "a water" in skill.said[-1][0] and "cola" not in skill.said[-1][0]
    assert skill.stop_session(Session("one")) and skill.can_converse(message("x", "two", "c"))


def test_the_face_is_sad_before_the_words(skill):
    skill.handle_order(message("open the drive in"))
    seen = []
    skill.bus.on("ovos.face.expression", lambda m: seen.append((m.data["steps"][0]["name"], len(skill.said))))
    skill.converse(message("eight nuggets", kind="c"))
    assert seen == [("sad", 1)] and len(skill.said) == 2


def test_a_tap(skill):
    skill.handle_order(message("i would like to order a burger"))
    value = skill.pages[-1][1]["items"][2]["value"]
    skill.handle_interaction(Message("gui.interaction", {"namespace": skill.skill_id, "event": "select", "data": {"value": value}},
                                     {"session": Session("default").serialize()}))
    assert "chicken burger" in skill.said[-1][0]


def test_a_quiet_customer_is_forgotten(skill):
    skill.handle_order(message("open the drive in"))
    skill.customers["default"]["seen"] -= 6 * 60
    assert not skill.can_converse(message("x", kind="c"))


def test_every_screen_is_proper_svg(counter):
    from ovos_skill_shopkeeper import screen
    for lang in ("da-DK", "en-US"):
        c = counter(lang)
        for said in ("", "burger", "4 cola", "vand", "milkshake", "nuggets", "kaffe coffee"):
            if said:
                c.hear(said)
            for show in ("order", "menu", "done"):
                for standing in (True, False):
                    svg = screen.draw(c, show, standing)
                    minidom.parseString(svg)
                    assert not re.search(r"(NaN|None|[{]n[}])", svg)
