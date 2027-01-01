import itertools
import os
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
_TMP = tempfile.mkdtemp(prefix="shopkeeper-tests-")
os.environ["XDG_CONFIG_HOME"] = os.path.join(_TMP, "config")
os.environ["XDG_DATA_HOME"] = os.path.join(_TMP, "data")

import pytest  # noqa: E402

from ovos_skill_shopkeeper.counter import Counter  # noqa: E402
from ovos_skill_shopkeeper.shop import SHOPS, Shop  # noqa: E402

_ids = itertools.count(1)


@pytest.fixture
def counter():
    def make(lang="da-DK", shop="burger-bar"):
        return Counter(Shop(SHOPS / shop, lang), rng=random.Random(1), number=7)
    return make


@pytest.fixture
def skill():
    from ovos_utils.fakebus import FakeBus
    from ovos_skill_shopkeeper import ShopkeeperSkill
    bus = FakeBus()
    s = ShopkeeperSkill(bus=bus, skill_id=f"ovos-skill-shopkeeper.test{next(_ids)}")
    s.said, s.pages = [], []
    s.speak = lambda text, expect_response=False, **k: s.said.append((text, expect_response))
    s.gui.show_page = lambda name, *a, **k: s.pages.append((name, {k: s.gui[k] for k in ("items", "image", "prompt") if k in s.gui}))
    s.gui.release = lambda: s.pages.append(("released", {}))
    yield s
    s.shutdown()
