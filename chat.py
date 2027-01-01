"""Order in the terminal, by typing. No microphone, no screen, no OpenVoiceOS running:

    python -m ovos_skill_shopkeeper.chat --lang da-DK
    python -m ovos_skill_shopkeeper.chat --shop hotdog-stand
"""
import argparse

from .counter import Counter
from .shop import Shop, every, find


def main():
    parser = argparse.ArgumentParser(description="Order by typing")
    parser.add_argument("--lang", default="en-US")
    parser.add_argument("--shop", default="burger-bar", help=", ".join(every()))
    parser.add_argument("--shops", help="a folder with your own shops")
    args = parser.parse_args()
    path = find(args.shop, args.shops)
    if not path:
        parser.error(f"no shop called {args.shop}; there are {', '.join(every(args.shops))}")
    counter = Counter(Shop(path, args.lang))
    reply = counter.welcome()
    while True:
        print(f"- {reply.text}")
        if reply.over:
            return
        try:
            reply = counter.hear(input("> "))
        except (EOFError, KeyboardInterrupt):
            return


if __name__ == "__main__":
    main()
