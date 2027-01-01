# Copyright 2027 Andreas Lorensen
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Shopkeeper - order at a drive-in by talking, as with a person.

A demo of a whole conversation in OpenVoiceOS: several things in one sentence,
questions when something is missing or unclear, second thoughts, the order read
back when asked for, and pictures of it all on a screen. Nothing is ordered.

    counter.py      the conversation: text in, text out
    understand.py   from a sentence to items, numbers, sizes
    shop.py         a shop, which is a folder of data (shops/)
    screen.py       the pictures
    this file       OpenVoiceOS: sentences in and out, one counter per customer

Every session has its own counter, so two customers never share an order.
"""
import time

from ovos_bus_client.message import Message
from ovos_bus_client.session import SessionManager
from ovos_utils import classproperty
from ovos_utils.process_utils import RuntimeRequirements
from ovos_workshop.decorators import intent_handler
from ovos_workshop.skills.converse import ConversationalSkill

from . import screen
from .counter import Counter
from .shop import Shop, ShopError, every, find
from .understand import normalise, phrases, says

DEFAULT_SHOP = "burger-bar"
DEFAULT_MINUTES = 5


class ShopkeeperSkill(ConversationalSkill):

    @classproperty
    def runtime_requirements(self):
        return RuntimeRequirements(
            internet_before_load=False, network_before_load=False,
            requires_internet=False, requires_network=False,
            no_internet_fallback=True, no_network_fallback=True,
        )

    def initialize(self):
        self.customers = {}          # session id -> {counter, seen, message}
        self.served = 0              # order numbers go from 1 to 99 and round again
        self._orientation = None     # how the screen stands, if it says so
        self.add_event("gui.interaction", self.handle_interaction)            # a tap on a picture (GUI-1)
        self.add_event(f"{self.skill_id}.select", self.handle_select)         # the same from an older GUI
        self.add_event("ovos.phal.sensor", self.handle_sensor)
        self.add_event("ovos.phal.sensor.get.response", self.handle_sensors)
        self.bus.emit(Message("ovos.phal.sensor.get", {"sensor_ids": ["screen_orientation"]}))

    # -- settings --------------------------------------------------------------------

    @property
    def minutes(self):
        """How long a customer may be quiet before the order is forgotten."""
        try:
            return max(1.0, float(self.settings.get("minutes", DEFAULT_MINUTES)))
        except (TypeError, ValueError):
            return DEFAULT_MINUTES

    def choose_shop(self, utterance):
        """The shop named in the sentence, else the one in the settings."""
        folder = self.settings.get("shops_dir")
        said = normalise(utterance)
        for shop_id in every(folder):
            try:
                shop = Shop(find(shop_id, folder), self.lang)
            except (ShopError, OSError, ValueError) as e:
                self.log.error(f"shop {shop_id} can't be used: {e}")
                continue
            names = phrases(shop.text("names")) + [shop.text("title")]
            if says(said, [normalise(n) for n in names if n]):
                return shop
        path = find(self.settings.get("shop", DEFAULT_SHOP), folder) or find(DEFAULT_SHOP)
        return Shop(path, self.lang)

    # -- the conversation --------------------------------------------------------------

    @staticmethod
    def _session(message=None):
        return SessionManager.get(message).session_id

    def customer(self, session_id):
        """The counter this session stands at, unless it went quiet too long ago."""
        now = time.time()
        for gone in [s for s, c in self.customers.items() if now - c["seen"] > self.minutes * 60]:
            del self.customers[gone]
        return self.customers.get(session_id)

    @intent_handler("order.intent")
    def handle_order(self, message):
        """"Open the drive-in", "I'd like to order a burger"."""
        utterance = message.data.get("utterance", "")
        try:
            shop = self.choose_shop(utterance)
        except (ShopError, OSError, ValueError) as e:
            self.log.error(f"the shop can't be used: {e}")
            self.speak(self.resources.load_json_file("words")["say.no_shop"])
            return
        self.served = self.served % 99 + 1
        counter = Counter(shop, number=self.served)
        self.customers[self._session(message)] = {"counter": counter, "seen": time.time(), "message": message}
        self.answer(counter, counter.welcome(utterance), message)

    def can_converse(self, message):
        return self.customer(self._session(message)) is not None

    def converse(self, message):
        customer = self.customer(self._session(message))
        said = (message.data.get("utterances") or [""])[0]
        if not customer or not said:
            return False
        customer.update(seen=time.time(), message=message)
        self.answer(customer["counter"], customer["counter"].hear(said), message)
        return True

    def answer(self, counter, reply, message):
        """Show and say a reply. The picture goes first, so it is there when the voice begins."""
        self.show(counter, reply)
        if reply.mood:                       # before the words, or the talking hides it
            self.bus.emit(message.forward("ovos.face.expression", {"steps": [{"name": reply.mood, "seconds": 3}]}))
        if reply.over:
            self.customers.pop(self._session(message), None)
            self.deactivate()
        else:
            self.activate(duration_minutes=self.minutes)
        self.speak(reply.text, expect_response=not reply.over)

    # -- the screen ----------------------------------------------------------------------

    @property
    def standing(self):
        layout = self.settings.get("layout", "auto")
        return (self._orientation if layout == "auto" else layout) == "portrait"

    def show(self, counter, reply):
        """Pictures to choose from when it is in doubt, otherwise the order so far."""
        if not self.settings.get("pictures", True):
            return
        if reply.over and reply.show != "done":
            self.gui.release()
            return
        if reply.options:
            self.gui["prompt"] = reply.prompt
            self.gui["items"] = [
                {"label": o["label"][:1].upper() + o["label"][1:], "value": o["value"],
                 "image": screen.picture(counter.shop, o["item"], o["opts"])} for o in reply.options]
            self.gui.show_page("SYSTEM_select", override_idle=True)
            return
        self.gui["image"] = screen.data_url(screen.draw(counter, reply.show, self.standing))
        self.gui["title"] = ""
        self.gui["caption"] = ""
        self.gui["fill"] = "PreserveAspectFit"
        self.gui["background_color"] = screen.WALL
        self.gui.show_page("SYSTEM_ImageFrame", override_idle=20 if reply.over else True)

    def handle_interaction(self, message):
        data = message.data or {}
        if data.get("namespace") == self.skill_id and data.get("event") == "select":
            self.tapped((data.get("data") or {}).get("value"), message)

    def handle_select(self, message):
        self.tapped((message.data or {}).get("value"), message)

    def tapped(self, value, message):
        """A picture was touched instead of an answer."""
        customer = self.customer(self._session(message))
        reply = customer and customer["counter"].tap(value)
        if reply:
            customer["seen"] = time.time()
            self.answer(customer["counter"], reply, message)

    def _stands(self, state):
        if state in ("portrait", "landscape"):
            self._orientation = state

    def handle_sensor(self, message):
        if message.data.get("sensor_id") == "screen_orientation":
            self._stands(message.data.get("state"))

    def handle_sensors(self, message):
        self._stands(((message.data.get("sensors") or {}).get("screen_orientation") or {}).get("state"))

    # -- stop --------------------------------------------------------------------------------

    def can_stop(self, message):
        return self.customer(self._session(message)) is not None

    def stop_session(self, session):
        """"Stop": this customer leaves; others keep their orders."""
        customer = self.customers.pop(session.session_id, None)
        if not customer:
            return False
        self.gui.release()
        return True
