# <img src='https://raw.githubusercontent.com/andlo/ovos-skill-shopkeeper/main/icon.png' card_color='#c8452d' width='50' height='50' style='vertical-align:bottom'/> Shopkeeper

Order at a drive-in by talking, as you would with a person. A demo of a whole conversation in OpenVoiceOS: nothing is ordered, and no food comes. Works on any OpenVoiceOS, also [Emkay](https://emkay.ai), in English and Danish.

![The order on the screen](https://raw.githubusercontent.com/andlo/ovos-skill-shopkeeper/main/docs/screens.png)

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
- **Nothing needs the screen.** The conversation is text in and text out ([counter.py](https://github.com/andlo/ovos-skill-shopkeeper/blob/main/counter.py)), so the same shopkeeper could answer a chat or a phone. That connection is not part of this skill.
- **Every customer has an order of their own**, kept by session.
- **No language model.** It follows rules and the shop's data, so it can't sell what isn't on the menu.
- **It never guesses about allergies.** It tells you to ask the staff.

Try it without a microphone:

```bash
pip install git+https://github.com/andlo/ovos-skill-shopkeeper
python -m ovos_skill_shopkeeper.chat --lang en-US
```

## Your own shop

A shop is a folder with two kinds of files: what it sells, and what things are called. The burger bar and the hot dog stand are made that way, without a line of code. See [Make a shop](https://github.com/andlo/ovos-skill-shopkeeper/blob/main/docs/make-a-shop.md).

## Settings

Which shop opens when none is named, a folder with your own shops, how long an order is remembered, and the pictures.

## Without the control panel

The settings are in `~/.config/mycroft/skills/ovos-skill-shopkeeper.andlo/settings.json`:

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

English and Danish. A new language needs `locale/<language>/` and a language file in each shop.

## Category

**Entertainment**

## Tags

#demo #conversation #ordering #drive-in

## License

Apache-2.0. Made by Andreas Lorensen. The shops, prices and pictures are made up for this skill.
