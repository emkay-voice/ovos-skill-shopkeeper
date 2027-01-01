# Make a shop

A shop is a folder with data. There is no code in it.

```
my-shops/
  bakery/
    shop.json       what it sells, what can be chosen and what it costs
    en-US.json      what things are called, and what the shop says
    croissant.svg   pictures, 200 x 200, standing on the line y=180
```

Point the setting `shops_dir` at `my-shops` and say "open the bakery", or try it by typing:

```bash
python -m ovos_skill_shopkeeper.chat --shops ~/my-shops --shop bakery
```

A mistake in the files is told when the shop opens, with the name of what is missing.

## shop.json

```json
{
  "colour": "#8a5a36",
  "scale": {"size.small": 0.75},
  "items": {
    "croissant": {"price": 18, "picture": "croissant", "extras": {"jam": 4}},
    "coffee": {"price": 20, "picture": "coffee",
      "choices": {"size": {"small": 0, "large": 8}}, "without": ["milk"]}
  }
}
```

| In an item | |
|---|---|
| `price` | What it costs with the cheapest choices |
| `picture` | An svg in the shop's folder, or one of those in [pictures/](../pictures) |
| `choices` | What must be chosen, in the order it is asked for, and what each adds to the price. An option can be another item, such as the drink in a meal |
| `extras` | What can be added, and its price |
| `without` | What can be left out |
| `pictures` | Another picture for an option: `{"strawberry": "shake-strawberry"}` |
| `includes` | Items that are always part of it, such as the fries in a meal |
| `absorbs` | The choice that is filled by the word before: "cheeseburger" in "cheeseburger meal" |
| `counted_by` | The choice a number means: "nine nuggets" is one box of nine. For a number there is no box for, the nearest is suggested |

`scale` draws an option smaller, so a small cola looks small.

## The language file

```json
{
  "title": "The Bakery",
  "names": "bakery",
  "welcome": "Good morning! What would you like?",
  "goodbye": "See you tomorrow.",
  "money": "{amount} kroner",
  "item.croissant.name": "croissant",
  "item.croissant.one": "a croissant",
  "item.croissant.many": "{n} croissants",
  "item.coffee.name": "coffee",
  "item.coffee.one": "a {size} coffee",
  "item.coffee.many": "{n} {size} coffees",
  "item.coffee.the": "the coffee",
  "item.coffee.said": "cup of coffee|black coffee",
  "size.small.one": "small",
  "size.large.one": "large",
  "size.large.said": "big",
  "ask.size": "Would you like {the} {options}?",
  "ingredient.jam": "jam",
  "ingredient.milk": "milk",
  "either.coffee+croissant": "breakfast"
}
```

- `.said` is what people say besides the name, with `|` between.
- An option can have a form of its own for one item, where the language needs it: `size.large.one` is "große", and `item.meal.size.large.one` is "großes". `.ask` is the form in a question: "klein, mittel oder groß?"
- `.short` is used in questions, where "cheese, chicken or veggie?" is enough.
- `either.a+b` is a word that can mean more than one thing. It makes the shopkeeper ask, and show both.
- `ask.either.a+b` is the question for a wide wish, such as "something to drink". Without it the shopkeeper says "Do you mean … or …?".
- `split` cuts compounds: with `menu`, "cheeseburgermenu" is heard as "cheeseburger menu".
- The sentences every shop shares are in `locale/<language>/words.json`.

## What doesn't fit yet

A hairdresser. That is not a basket to fill but a free hour to find, and it needs another kind of conversation.
