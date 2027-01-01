# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-shopkeeper/main/icon.png' card_color='#c8452d' width='50' height='50' style='vertical-align:bottom'/> Shopkeeper

**A demo.** Shopkeeper shows what a voice assistant can also be used for: a whole conversation, in this case ordering at a drive-in. It greets you, takes the order, asks when something is missing or unclear, and reads the order back, as a person would.

[![Watch the film: Emkay at the drive-in](https://raw.githubusercontent.com/emkay-voice/ovos-skill-shopkeeper/main/docs/film.jpg)](https://github.com/emkay-voice/ovos-skill-shopkeeper/blob/main/docs/film.mp4)

*[Watch the film](https://github.com/emkay-voice/ovos-skill-shopkeeper/blob/main/docs/film.mp4) (3 minutes). The answers and the screen are the skill's own; the voices are added afterwards.*

Made for [Emkay](https://emkay.ai), works on any OpenVoiceOS. In English, Danish, German, French and Spanish.

## It is a demo

- **Nothing is ordered.** No order is sent anywhere, nobody cooks it, and it never asks for payment. It says so itself at the end.
- **The shops are made up**, and so are their menus, prices and pictures. They have nothing to do with any real restaurant.
- **It is not ready for a real counter.** That would take a connection to a till and a kitchen, somebody to take over when it goes wrong, and testing with real voices in real noise. So far it has been tested with typed sentences.
- **What it is for:** to try, to show others, and to borrow from. If you are making a skill that has to hold a longer conversation, the code is meant to be read.

## A conversation

![The order on the screen](https://raw.githubusercontent.com/emkay-voice/ovos-skill-shopkeeper/main/docs/screens.png)

> - Hello and welcome to The Burger Corner! What can I get you?
> - *I'd like a cheeseburger meal and two cokes*
> - Would you like the meal medium or large?
> - *Large*
> - A drink comes with the meal. Should that be one of the colas?
> - *Yes*
> - Sure. A large cheeseburger meal with cola. Would you like the cola small, medium or large?
> - *Small please, and some chicken*
> - Certainly. A small cola. Do you mean chicken burger or nuggets?

## Examples

- "Open the drive in"
- "I would like to order a burger"
- "Open the hot dog stand"

And when you are there:

- "Two large colas and small fries without salt"
- "No wait, make it three"
- "What have I ordered?" – at any time
- "What did you say?"
- "How much is a milkshake?"
- "Remove the cola"
- "That's all"

## How it works

- **It asks when it doesn't know.** A missing size, or a word that can mean two things. The screen shows pictures to choose from, and they can be tapped.
- **It says no nicely.** Ask for eight nuggets, and it is sorry: there are 6, 9 and 12. Then it suggests the nearest.
- **It reads the order back** whenever you ask, and always before it is done.
- **Nothing needs the screen.** The conversation is text in and text out ([counter.py](https://github.com/emkay-voice/ovos-skill-shopkeeper/blob/main/counter.py)), so the same shopkeeper could answer a chat or a phone. That connection is not part of this skill.
- **Every customer has an order of their own**, kept by session.
- **No language model.** It follows rules and the shop's data, so it can't sell what isn't on the menu.
- **It never guesses about allergies.** It tells you to ask the staff.

Try it without a microphone:

```bash
pip install git+https://github.com/emkay-voice/ovos-skill-shopkeeper
python -m ovos_skill_shopkeeper.chat --lang en-US
```

## Your own shop

A shop is a folder with two kinds of files: what it sells, and what things are called. The burger bar and the hot dog stand are made that way, without a line of code. See [Make a shop](https://github.com/emkay-voice/ovos-skill-shopkeeper/blob/main/docs/make-a-shop.md).

## Settings

Which shop opens when none is named, a folder with your own shops, how long an order is remembered, and the pictures.

## Without the control panel

The settings are in `~/.config/mycroft/skills/ovos-skill-shopkeeper.emkay-voice/settings.json`:

| Setting | Default | What it does |
|---|---|---|
| `shop` | `"burger-bar"` | The shop that opens when none is named; the other is `"hotdog-stand"` |
| `shops_dir` | `""` | A folder with your own shops |
| `minutes` | `5` | Minutes of silence before the order is forgotten |
| `pictures` | `true` | Show pictures |
| `layout` | `"auto"` | `"portrait"` or `"landscape"` if the screen doesn't say how it stands |

For example, the hot dog stand, and more time to think:

```json
{
  "shop": "hotdog-stand",
  "minutes": 15
}
```

## Languages

English, Danish, German, French and Spanish. The German, French and Spanish are machine translated, and nobody who speaks them has read them yet, so corrections are very welcome.

Here a new language is not only a translation. The shopkeeper has to *understand* "without", "no, wait" and "make that two" in it as well, and bend its words the right way: "ein großes Menü" but "eine große Cola". A new language needs `locale/<language>/` and a language file in each shop, and sentences in `tests/test_languages.py`. [Make a shop](https://github.com/emkay-voice/ovos-skill-shopkeeper/blob/main/docs/make-a-shop.md) tells about the forms.

## Category

**Entertainment**

## Tags

#emkay #demo #conversation #ordering #drive-in

## Questions and ideas

Ask, share an idea or show what you made in [Store & Skills](https://github.com/orgs/emkay-voice/discussions/categories/store-skills) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-skill-shopkeeper/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen. The shops, prices and pictures are made up for this skill.
