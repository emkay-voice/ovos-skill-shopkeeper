"""Single sentences, and the order they must give."""
import pytest

DANISH = [
    ("en cola", "1 cola"), ("to store cola", "2 cola large"), ("en stor cola og en lille cola", "1 cola large, 1 cola small"),
    ("tre colaer", "3 cola"), ("en stor colla", "1 cola large"), ("cola, stor", "1 cola large"), ("nuggets, ni", "1 nuggets 9"),
    ("store cola, to tak", "2 cola large"),
    ("jeg vil gerne have en hamburger tak", "1 hamburger"), ("må jeg bede om to cheeseburgere", "2 cheeseburger"),
    ("en hamburger uden løg", "1 hamburger -onion"), ("en hamburger uden løg og ketchup", "1 hamburger -onion -ketchup"),
    ("en hamburger med ekstra bacon", "1 hamburger +bacon"), ("en burger med ost", "1 cheeseburger"),
    ("en hamburger uden løg og en cola", "1 hamburger -onion, 1 cola"),
    ("en stor cheeseburgermenu med cola", "1 meal cheeseburger cola large"),
    ("en cheeseburger menu", "1 meal cheeseburger"), ("to burgermenuer", "2 meal"), ("en mellem menu med vand", "1 meal medium water"),
    ("en kyllingeburgermenu og en cola", "1 meal chicken_burger, 1 cola"),
    ("seks nuggets", "1 nuggets 6"), ("9 nuggets", "1 nuggets 9"), ("to gange seks nuggets", "2 nuggets 6"), ("nuggets", "1 nuggets"),
    ("en lille pommes frites", "1 fries small"), ("små fritter uden salt", "1 fries small -salt"), ("pomfritter", "1 fries"),
    ("en milkshake med jordbær", "1 milkshake strawberry"), ("en jordbær milkshake", "1 milkshake strawberry"),
    ("en cola uden is", "1 cola -ice"), ("en cola zero", "1 cola_zero"), ("en burger", "1 ?4"), ("noget med kylling", "1 ?2"),
    ("en sodavand og en kaffe", "1 ?3, 1 coffee"), ("en is", "1 ?2"), ("en hamburger, en cola og en vand", "1 hamburger, 1 cola, 1 water"),
]
ENGLISH = [
    ("a coke", "1 cola"), ("two large colas", "2 cola large"), ("I'd like a cheeseburger, please", "1 cheeseburger"),
    ("a burger with no onion", "1 ?4 -onion"), ("a hamburger without pickles and ketchup", "1 hamburger -pickles -ketchup"),
    ("a large cheeseburger meal with a coke", "1 meal cheeseburger cola large"), ("a meal with a coke and a coffee", "1 meal cola, 1 coffee"),
    ("a large cheeseburger meal with coke", "1 meal cheeseburger cola large"), ("two chicken burger meals", "2 meal chicken_burger"),
    ("nine nuggets", "1 nuggets 9"), ("Nuggets. Nine of them.", "1 nuggets 9"), ("Barbecue. No, wait. Ketchup.", "1 ketchup"),
    ("a six piece chicken nuggets", "1 nuggets 6"), ("small fries and a water", "1 fries small, 1 water"),
    ("a strawberry milkshake", "1 milkshake strawberry"), ("an ice cream", "1 ice_cream"), ("a cola without ice", "1 cola -ice"),
    ("can I get a soda", "1 ?3"), ("some chicken", "1 ?2"), ("a hamburger with extra cheese", "1 hamburger +cheese"),
    ("a diet coke", "1 cola_zero"), ("a large orange soda and a coffee", "1 orange_soda large, 1 coffee"),
]


def short(line):
    if not line["item"]:
        return f"{line['n']} ?{len(line['which'])}" + "".join(f" -{x}" for x in line["without"])
    return " ".join([str(line["n"]), line["item"]] + sorted(line["opts"].values())
                    + [f"-{x}" for x in line["without"]] + [f"+{x}" for x in line["extra"]])


def check(c, said, wanted):
    c.hear(said)
    assert ", ".join(short(line) for line in c.lines) == wanted


@pytest.mark.parametrize("said, wanted", DANISH)
def test_danish(counter, said, wanted):
    check(counter("da-DK"), said, wanted)


@pytest.mark.parametrize("said, wanted", ENGLISH)
def test_english(counter, said, wanted):
    check(counter("en-US"), said, wanted)
