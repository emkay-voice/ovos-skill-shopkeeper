"""German, French and Spanish: single sentences, second thoughts, and words that bend."""
import pytest

from ovos_skill_shopkeeper.counter import LOCALE
from ovos_skill_shopkeeper.shop import SHOPS, Shop, every
from ovos_skill_shopkeeper.understand import normalise, phrases, says

from test_conversation import order, talk
from test_understand import short

SENTENCES = {
    "de-DE": [
        ("eine Cola", "1 cola"), ("zwei große Colas", "2 cola large"), ("ein großes Cheeseburgermenü mit einer Cola", "1 meal cheeseburger cola large"),
        ("Ich hätte gern einen Hamburger ohne Zwiebeln und Gurken", "1 hamburger -onion -pickles"), ("neun Nuggets", "1 nuggets 9"),
        ("zwei mal sechs Nuggets", "2 nuggets 6"), ("einen Erdbeermilchshake", "1 milkshake strawberry"), ("einen Milchshake mit Vanille", "1 milkshake vanilla"),
        ("eine Cola ohne Eis", "1 cola -ice"), ("ein Eis", "1 ice_cream"), ("ein Eis und eine Cola ohne Eis", "1 ice_cream, 1 cola -ice"),
        ("zwei Burger", "2 ?4"), ("etwas mit Hähnchen", "1 ?2"), ("einen Hähnchenburger mit extra Käse", "1 chicken_burger +cheese"),
        ("eine kleine Pommes ohne Salz", "1 fries small -salt"), ("einen Hamburger, kein Ketchup", "1 hamburger -ketchup"),
        ("zwei mittlere Menüs mit Wasser", "2 meal medium water"), ("einen vegetarischen Burger", "1 veggie_burger"),
        ("zum Trinken einen Kaffee", "1 coffee"), ("eine Orangenlimonade, groß", "1 orange_soda large"), ("ein kaltes Getränk", "1 ?4")],
    "fr-FR": [
        ("un coca", "1 cola"), ("deux grands cocas", "2 cola large"), ("un grand menu cheeseburger avec un coca", "1 meal cheeseburger cola large"),
        ("je voudrais un hamburger sans oignons et cornichons", "1 hamburger -onion -pickles"), ("neuf nuggets", "1 nuggets 9"),
        ("deux boîtes de six nuggets", "2 nuggets 6"), ("un milkshake à la fraise", "1 milkshake strawberry"), ("un milkshake vanille", "1 milkshake vanilla"),
        ("un coca sans glaçons", "1 cola -ice"), ("une glace", "1 ice_cream"), ("deux burgers", "2 ?4"), ("quelque chose au poulet", "1 ?2"),
        ("deux burgers au poulet avec supplément fromage", "2 chicken_burger +cheese"), ("une petite frite sans sel", "1 fries small -salt"),
        ("un hamburger, pas de ketchup", "1 hamburger -ketchup"), ("deux menus moyens avec de l'eau", "2 meal medium water"),
        ("un burger végétarien", "1 veggie_burger"), ("et à boire, un café", "1 coffee"), ("un soda à l'orange, grand", "1 orange_soda large"),
        ("une boisson fraîche", "1 ?4"), ("j'aimerais deux sodas à l'orange s'il vous plaît", "2 orange_soda"), ("un cola zéro", "1 cola_zero")],
    "es-ES": [
        ("una cola", "1 cola"), ("dos colas grandes", "2 cola large"), ("un menú grande de hamburguesa con queso con una cola", "1 meal cheeseburger cola large"),
        ("quiero una hamburguesa clásica sin cebolla y pepinillos", "1 hamburger -onion -pickles"), ("nueve nuggets", "1 nuggets 9"),
        ("dos cajas de seis nuggets", "2 nuggets 6"), ("un batido de fresa", "1 milkshake strawberry"), ("un batido, vainilla", "1 milkshake vanilla"),
        ("una cola sin hielo", "1 cola -ice"), ("un helado", "1 ice_cream"), ("dos hamburguesas", "2 ?4"), ("algo con pollo", "1 ?2"),
        ("dos hamburguesas de pollo con extra de queso", "2 chicken_burger +cheese"), ("unas patatas pequeñas sin sal", "1 fries small -salt"),
        ("una hamburguesa clásica sin kétchup", "1 hamburger -ketchup"), ("dos menús medianos con agua", "2 meal medium water"),
        ("una hamburguesa vegetal", "1 veggie_burger"), ("y para beber un café", "1 coffee"), ("un refresco de naranja grande", "1 orange_soda large"),
        ("una bebida fría", "1 ?4"), ("tres raciones de patatas fritas por favor", "3 fries"), ("dos colas zero", "2 cola_zero")],
}


@pytest.mark.parametrize("lang, said, wanted", [(lang, *pair) for lang, pairs in SENTENCES.items() for pair in pairs])
def test_sentences(counter, lang, said, wanted):
    c = counter(lang)
    talk(c, said)
    assert order(c) == wanted


@pytest.mark.parametrize("lang, said", [
    ("de-DE", ["einen Erdbeermilchshake", "mach daraus zwei"]), ("de-DE", ["einen Erdbeermilchshake", "noch einen"]),
    ("fr-FR", ["un milkshake à la fraise", "mettez-en deux"]), ("fr-FR", ["un milkshake à la fraise", "encore un"]),
    ("es-ES", ["un batido de fresa", "que sean dos"]), ("es-ES", ["un batido de fresa", "otro más"])])
def test_make_that_two(counter, lang, said):
    c = counter(lang)
    talk(c, *said)
    assert order(c) == "2 milkshake strawberry"


@pytest.mark.parametrize("lang, said, wanted", [
    ("de-DE", ["eine kleine Cola", "nein warte, lieber eine Orangenlimo"], "1 orange_soda small"),
    ("de-DE", ["einen Kaffee, nein, doch ein Wasser"], "1 water"),
    ("de-DE", ["eine kleine Cola und einen Kaffee", "mach die Cola groß"], "1 cola large, 1 coffee"),
    ("de-DE", ["eine kleine Cola", "insgesamt drei Colas"], "3 cola small"),
    ("de-DE", ["einen Kaffee und ein Wasser", "nehmen Sie den Kaffee wieder raus"], "1 water"),
    ("de-DE", ["einen Hamburger", "doch keine Zwiebeln"], "1 hamburger -onion"),
    ("de-DE", ["einen Kaffee und ein Wasser", "ich möchte doch keinen Kaffee"], "1 water"),
    ("fr-FR", ["un petit coca", "non attendez, plutôt un soda à l'orange"], "1 orange_soda small"),
    ("fr-FR", ["un petit coca et un café", "changez le coca en grand"], "1 cola large, 1 coffee"),
    ("fr-FR", ["un petit coca", "trois cocas en tout"], "3 cola small"),
    ("fr-FR", ["un café et une eau", "enlevez le café"], "1 water"),
    ("fr-FR", ["un hamburger", "sans les oignons"], "1 hamburger -onion"),
    ("fr-FR", ["un café et une eau", "je ne veux plus de café"], "1 water"),
    ("es-ES", ["una cola pequeña", "no, espera, mejor un refresco de naranja"], "1 orange_soda small"),
    ("es-ES", ["una cola pequeña y un café", "cambia la cola a grande"], "1 cola large, 1 coffee"),
    ("es-ES", ["una cola pequeña", "tres colas en total"], "3 cola small"),
    ("es-ES", ["un café y un agua", "quita el café"], "1 water"),
    ("es-ES", ["una hamburguesa clásica", "no quiero cebolla"], "1 hamburger -onion"),
    ("es-ES", ["un café y un agua", "ya no quiero el café"], "1 water")])
def test_second_thoughts(counter, lang, said, wanted):
    c = counter(lang)
    talk(c, *said)
    assert order(c) == wanted


@pytest.mark.parametrize("lang, said, heard", [
    ("de-DE", ["ein Cheeseburgermenü mit Cola"], "Das Menü: mittel oder groß?"), ("de-DE", ["ein großes Menü mit Hamburger und Cola"], "in großes Hamburger-Menü mit Cola"),
    ("de-DE", ["zwei große Hamburgermenüs mit Cola"], "wei große Hamburger-Menüs mit Cola"), ("de-DE", ["eine große Cola"], "ine große Cola"),
    ("fr-FR", ["une frite"], "Quelle taille pour la frite : petite, moyenne ou grande ?"), ("fr-FR", ["deux grandes frites"], "eux grandes frites"),
    ("fr-FR", ["un milkshake"], "vanille, fraise ou chocolat ?"), ("fr-FR", ["un grand coca"], "n grand cola"),
    ("es-ES", ["una cola"], "¿De qué tamaño la cola: pequeña, mediana o grande?"), ("es-ES", ["un refresco de naranja pequeño"], "n refresco de naranja pequeño"),
    ("es-ES", ["dos colas pequeñas"], "os colas pequeñas"), ("es-ES", ["un batido"], "vainilla, fresa o chocolate?")])
def test_words_bend(counter, lang, said, heard):
    """"ein großes Menü" but "eine große Cola", "une grande frite" but "un grand cola"."""
    assert heard in talk(counter(lang), *said).text


@pytest.mark.parametrize("lang, eight, yes", [("de-DE", "acht Nuggets", "ja gern"), ("fr-FR", "huit nuggets", "oui d'accord"),
                                              ("es-ES", "ocho nuggets", "sí, vale")])
def test_eight_nuggets(counter, lang, eight, yes):
    c = counter(lang)
    reply = talk(c, eight)
    assert reply.mood == "sad" and "9" in reply.text
    talk(c, yes)
    assert order(c) == "1 nuggets 9"


@pytest.mark.parametrize("lang, repeat, pizza, allergy, done, yes", [
    ("de-DE", "Was habe ich bestellt?", "eine Pizza bitte", "Sind da Nüsse drin?", "Das wär's", "Ja, stimmt"),
    ("fr-FR", "Qu'est-ce que j'ai commandé ?", "une pizza s'il vous plaît", "Il y a des noix dedans ?", "Ce sera tout, merci", "Oui, c'est ça"),
    ("es-ES", "¿Qué he pedido?", "una pizza, por favor", "¿Lleva frutos secos?", "Eso es todo, gracias", "Sí, correcto")])
def test_the_rest_of_the_way(counter, lang, repeat, pizza, allergy, done, yes):
    c = counter(lang)
    talk(c, {"de-DE": "einen Kaffee", "fr-FR": "un café", "es-ES": "un café"}[lang])
    for said in (repeat, pizza, allergy):
        assert talk(c, said).text
        assert order(c) == "1 coffee"
    assert talk(c, pizza).mood == "sad"
    reply = talk(c, done)
    assert c.state["asked"]["kind"] == "confirm" and "20" in reply.text
    assert talk(c, yes).over


@pytest.mark.parametrize("lang, said", [("de-DE", ["einen französischen Hotdog mit Ketchup"]), ("fr-FR", ["un hot-dog français avec ketchup"]),
                                        ("es-ES", ["un perrito francés con kétchup"]), ("en-US", ["a French hot dog with ketchup"]),
                                        ("da-DK", ["en fransk hotdog med ketchup"])])
def test_ketchup_in_a_french_hot_dog_is_not_a_dip(counter, lang, said):
    c = counter(lang, "hotdog-stand")
    talk(c, *said)
    assert order(c) == "1 french_hot_dog ketchup_dressing"


@pytest.mark.parametrize("lang, said, wanted", [
    ("de-DE", "zwei Hotdogs mit allem ohne Zwiebeln und eine gegrillte Wurst", "2 hot_dog everything -onion, 1 sausage grilled"),
    ("fr-FR", "deux hot-dogs avec tout sans oignons et une saucisse grillée", "2 hot_dog everything -onion, 1 sausage grilled"),
    ("es-ES", "dos perritos con todo sin cebolla y una salchicha a la parrilla", "2 hot_dog everything -onion, 1 sausage grilled")])
def test_hot_dog_stand(counter, lang, said, wanted):
    c = counter(lang, "hotdog-stand")
    talk(c, said)
    assert order(c) == wanted
    assert all(short(line) for line in c.lines)


ORDERS = {"da-DK": "bestille", "en-US": "order", "de-DE": "bestellen", "fr-FR": "commander", "es-ES": "pedir"}


@pytest.mark.parametrize("lang, said", [(lang, said) for lang in ORDERS
                                        for said in (LOCALE / lang / "order.intent").read_text(encoding="utf-8").splitlines()])
def test_naming_the_shop_orders_nothing(counter, lang, said):
    """"Open the hot dog stand" is no hot dog, "I'd like to order a burger" is a burger."""
    shop = next((s for s in every() if says(normalise(said), [normalise(n) for n in phrases(Shop(SHOPS / s, lang).text("names"))])),
                "burger-bar")
    c = counter(lang, shop)
    c.welcome(said)
    wishes = ORDERS[lang] in said.split() and not any(w in said for w in (" mad ", " food ", " essen ", " manger ", " comida "))
    assert len(c.lines) == (1 if wishes else 0)
