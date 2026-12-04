"""FBPoison: the reaction box, the comment box and the links - offline.

Measured on the fleet's own FBPoison debug folder (1,749 files, Aug-Nov 2026):
552 react failures were "no-tray". On 119 of them the quick-emoji strip that
Facebook Lite raises over the comment box (8 equal cells, the first a red
heart) had been taken for the post's Like row: the heart was long-pressed as
"Like", which TYPES it, and the retry left "❤️❤️" in the comment box. Launcher
icons passed the reaction-box check on 39 non-Facebook screens. A first link
that would not open ended the whole phone. Geometry below is from those real
dumps (bounds only). No phone, ADB or network is used.
"""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "FBPoison"))


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(module)
    return module


P = _load(ROOT / "FBPoison" / "core.py", "fbpoison_react_guard_core")


def node(cls, bounds, text="", clickable=True, package="com.facebook.lite"):
    x1, y1, x2, y2 = bounds
    return (f'<node class="android.{cls}" package="{package}" '
            f'bounds="[{x1},{y1}][{x2},{y2}]" text="{text}" content-desc="" '
            f'clickable="{"true" if clickable else "false"}" />')


def screen(nodes, width=720, height=1612, package="com.facebook.lite"):
    return ('<?xml version="1.0" encoding="UTF-8"?><hierarchy rotation="0">'
            f'<node class="android.widget.FrameLayout" package="{package}" '
            f'bounds="[0,0][{width},{height}]" text="" content-desc="" clickable="false">'
            + "".join(nodes) + "</node></hierarchy>")


ACTION_ROW = [node("view.ViewGroup", (x, 1016, x + 240, 1096)) for x in (0, 240, 480)]
COMPOSER = node("widget.MultiAutoCompleteTextView", (116, 1520, 472, 1588),
                text="Comment as Jie Jie")
EMOJI_STRIP = [node("view.ViewGroup", (x, 1386, x + 90, 1498)) for x in range(0, 720, 90)]


class Phone:
    _frozen = True
    serial = None

    def __init__(self, xml, size=(720, 1612)):
        self.xml, self.size = xml, size

    def dump_hierarchy(self, *a, **k):
        return self.xml

    def window_size(self):
        return self.size


class LikeRowTests(unittest.TestCase):
    def test_the_quick_emoji_strip_is_never_the_like_row(self):
        # The 119 "❤️❤️" failures: strip on screen, the post's row scrolled away.
        phone = Phone(screen(EMOJI_STRIP + [COMPOSER]))
        self.assertIsNone(P._find_post_like(phone))

    def test_the_real_row_is_still_found_with_the_strip_on_screen(self):
        phone = Phone(screen(ACTION_ROW + EMOJI_STRIP + [COMPOSER]))
        self.assertEqual(P._find_post_like(phone), (120, 1056))

    def test_the_comment_box_zone_starts_at_the_strip(self):
        self.assertEqual(P._composer_band_top(Phone(screen(EMOJI_STRIP + [COMPOSER]))), 1386)
        self.assertEqual(P._composer_band_top(Phone(screen(ACTION_ROW + [COMPOSER]))), 1520)
        self.assertIsNone(P._composer_band_top(Phone(screen(ACTION_ROW))))

    def test_a_remembered_like_inside_the_comment_zone_is_refused(self):
        phone = Phone(screen(ACTION_ROW + EMOJI_STRIP + [COMPOSER]))
        self.assertFalse(P._clickable_at(phone, (45, 1442)))     # the red heart
        self.assertTrue(P._clickable_at(phone, (120, 1056)))     # the real Like


class ReactionBoxTests(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(P.time, "sleep")
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = patch.object(P, "stop_requested", return_value=False)
        patcher.start()
        self.addCleanup(patcher.stop)

    @staticmethod
    def tray(package="com.facebook.lite", top=600):
        # 3 over 4, 104x104 emojis - the post tray's measured size
        row1 = [node("widget.ImageView", (x, top, x + 104, top + 104), package=package)
                for x in (162, 308, 454)]
        row2 = [node("widget.ImageView", (x, top + 130, x + 104, top + 234), package=package)
                for x in (89, 235, 381, 527)]
        return row1 + row2

    def test_facebook_lites_tray_is_seen(self):
        phone = Phone(screen(ACTION_ROW + self.tray() + [COMPOSER]))
        self.assertTrue(P._wait_for_reaction_tray(phone, timeout=0.01))
        points = P.find_reaction_tray_points(phone, like_point=(120, 1056))
        self.assertEqual(len(points), 7)

    def test_launcher_icons_are_not_a_reaction_box(self):
        # 24 TECNO launcher, 13 Google Search Lite and 2 more real screens
        # used to pass - and the next tap opened an app.
        icons = self.tray(package="com.transsion.hilauncher", top=400)
        phone = Phone(screen(icons, package="com.transsion.hilauncher"))
        self.assertFalse(P._wait_for_reaction_tray(phone, timeout=0.01))

    def test_the_emoji_strip_over_the_comment_box_is_not_a_reaction_box(self):
        strip = [node("widget.ImageView", (x + 4, 1390, x + 86, 1494)) for x in range(0, 720, 90)]
        phone = Phone(screen(ACTION_ROW + strip + [COMPOSER]))
        self.assertFalse(P._wait_for_reaction_tray(phone, timeout=0.01))


class StrayDraftTests(unittest.TestCase):
    class LivePhone(Phone):
        def __init__(self, text):
            super().__init__(screen(ACTION_ROW + [node(
                "widget.MultiAutoCompleteTextView", (116, 1520, 472, 1588), text=text)]))
            self.cleared = []
            phone = self

            class Box:
                exists = True

                def set_text(self, value):
                    phone.cleared.append(value)
            self._box = Box()

        def __call__(self, **selector):
            return self._box

    def test_hearts_a_press_typed_are_cleared(self):
        phone = self.LivePhone("❤️❤️")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(P._clear_stray_draft(phone))
        self.assertEqual(phone.cleared, [""])

    def test_the_empty_box_hint_is_left_alone(self):
        for hint in ("Comment as Jie Jie", "Write a comment…", "Sumulat ng comment...", ""):
            with self.subTest(hint=hint):
                phone = self.LivePhone(hint)
                self.assertFalse(P._clear_stray_draft(phone))
                self.assertEqual(phone.cleared, [])


STICKERS = [node("view.ViewGroup", (x, 1340, x + 108, 1448)) for x in range(0, 648, 108)]
STICKER_CLOSE = node("view.ViewGroup", (648, 1356, 720, 1428))
TAGLISH_BOX = node("widget.MultiAutoCompleteTextView", (116, 1472, 472, 1540),
                   text="Sumulat ng comment...")


class SuggestionBarTests(unittest.TestCase):
    """Sticker suggestions (6 stickers + its own close button) and the emoji
    strip, measured on the fleet's screens. Pressing a sticker POSTS it."""

    def test_sticker_suggestions_and_their_close_button_are_recognised(self):
        bar = P._composer_popup(Phone(screen(STICKERS + [STICKER_CLOSE, TAGLISH_BOX])))
        self.assertEqual(len(bar["cells"]), 6)
        self.assertEqual(bar["close"], (684, 1392))
        self.assertEqual(bar["bounds"], (0, 1340, 720, 1448))

    def test_the_emoji_strip_is_a_bar_without_a_close_button(self):
        bar = P._composer_popup(Phone(screen(EMOJI_STRIP + [COMPOSER])))
        self.assertEqual(len(bar["cells"]), 8)
        self.assertIsNone(bar["close"])
        self.assertIsNone(P._composer_popup(Phone(screen(ACTION_ROW + [COMPOSER]))))

    def test_nothing_on_a_sticker_is_ever_pressed(self):
        phone = Phone(screen(STICKERS + [STICKER_CLOSE, TAGLISH_BOX]))
        self.assertEqual(P._composer_band_top(phone), 1340)
        for x in range(54, 648, 108):
            self.assertTrue(P._in_composer_zone(phone, (x, 1394)))

    def test_clearing_presses_only_the_close_button(self):
        class LivePhone(Phone):
            def __init__(self):
                super().__init__(screen(STICKERS + [STICKER_CLOSE, TAGLISH_BOX]))
                self.clicks = []

            def click(self, x, y):
                self.clicks.append((x, y))
                self.xml = screen(ACTION_ROW + [TAGLISH_BOX])   # the bar is gone

        phone = LivePhone()
        with patch.object(P.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(P.clear_composer_popup(phone))
        self.assertEqual(phone.clicks, [(684, 1392)])

    def test_the_emoji_strip_is_never_pressed_only_the_keyboard_is_closed(self):
        class LivePhone(Phone):
            serial = "BOX1"

            def __init__(self):
                super().__init__(screen(EMOJI_STRIP + [COMPOSER]))
                self.clicks, self.keys = [], []

            def click(self, x, y):
                self.clicks.append((x, y))

            def press(self, key):
                self.keys.append(key)

        for keyboard in (False, True):
            with self.subTest(keyboard=keyboard):
                phone = LivePhone()
                with patch.object(P, "_keyboard_shown", return_value=keyboard), \
                        patch.object(P.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
                    P.clear_composer_popup(phone)
                self.assertEqual(phone.clicks, [])
                self.assertEqual(phone.keys, ["back"] if keyboard else [])

    def test_a_swipe_never_starts_on_a_sticker(self):
        phone = Phone(screen(STICKERS + [STICKER_CLOSE, TAGLISH_BOX]))
        for start in (0.85, 0.72):
            with self.subTest(start=start):
                x1, y1, x2, y2 = P._swipe_path(P.TouchMap(phone), start, start - 0.3)
                self.assertLess(y1, 1340)

    def test_a_like_button_under_the_bar_is_not_pressed(self):
        class LivePhone(Phone):
            serial = None

            def __init__(self):
                super().__init__(screen(STICKERS + [STICKER_CLOSE, TAGLISH_BOX]))
                self.long_clicks = []

            def long_click(self, *args):
                self.long_clicks.append(args)

            def click(self, *args):
                pass                     # the close button "fails" to close it

        phone = LivePhone()
        with patch.object(P, "_fb_foreground", return_value=True), \
                patch.object(P, "stop_requested", return_value=False), \
                patch.object(P.time, "sleep"), contextlib.redirect_stdout(io.StringIO()):
            status = P._react_at_row(phone, "love", (54, 1394), "post", refind=lambda: None)
        self.assertEqual(status, "react-failed:like-covered")
        self.assertEqual(phone.long_clicks, [])


class ScrollUntilTheReactionBoxIsClearTests(unittest.TestCase):
    """If Poison still cannot react, it scrolls the post down until the Like
    button sits clear of the sticker/emoji bar, then tries once more."""

    class ScrollingPhone(Phone):
        serial = None

        def __init__(self, screens):
            super().__init__(screens[0])
            self.screens, self.swipes = list(screens), []

        def swipe(self, x1, y1, x2, y2, seconds):
            self.swipes.append((x1, y1, x2, y2))
            if len(self.screens) > 1:
                self.screens.pop(0)
            self.xml = self.screens[0]

    def setUp(self):
        for target, value in ((P, "on_post_view"), (P, "abort_sleep")):
            patcher = patch.object(target, value, return_value=True)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(P, "stop_requested", return_value=False)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_it_scrolls_down_until_the_like_button_is_clear_of_the_stickers(self):
        hidden_row = [node("view.ViewGroup", (x, 1380, x + 240, 1460)) for x in (0, 240, 480)]
        bar = STICKERS + [STICKER_CLOSE, TAGLISH_BOX]
        phone = self.ScrollingPhone([screen(hidden_row + bar), screen(ACTION_ROW + bar)])
        self.assertEqual(P._scroll_like_into_clear(phone), (120, 1056))
        self.assertEqual(len(phone.swipes), 1)
        self.assertLess(phone.swipes[0][1], 1340)      # finger never on a sticker

    def test_it_gives_up_when_the_post_stops_moving(self):
        bar = STICKERS + [STICKER_CLOSE, TAGLISH_BOX]
        phone = self.ScrollingPhone([screen(bar)])     # no Like row ever shows
        self.assertIsNone(P._scroll_like_into_clear(phone))
        self.assertEqual(len(phone.swipes), 1)

    def test_a_covered_react_scrolls_and_tries_again(self):
        phone = Phone("<hierarchy/>")
        calls = []

        def react_at_row(d, reaction, like, surface, refind=None, **kw):
            calls.append(like)
            return "react-failed:like-covered" if len(calls) == 1 else "reacted:love"

        patches = [patch.object(P, "_fb_foreground", return_value=True),
                   patch.object(P, "is_action_blocked", return_value=False),
                   patch.object(P, "detect_surface", return_value=P.SURFACE_POST),
                   patch.object(P, "_clear_stray_draft"),
                   patch.object(P, "clear_composer_popup"),
                   patch.object(P, "recall_long_press", return_value=1.5),
                   patch.object(P, "_scroll_to_post_like", return_value=(54, 1394)),
                   patch.object(P, "_react_at_row", side_effect=react_at_row),
                   patch.object(P, "_scroll_like_into_clear", return_value=(120, 1056))]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(P.react(phone, "love"), "reacted:love")
        self.assertEqual(calls, [(54, 1394), (120, 1056)])

    def test_a_reel_is_never_scrolled(self):
        phone = Phone("<hierarchy/>")
        patches = [patch.object(P, "_fb_foreground", return_value=True),
                   patch.object(P, "is_action_blocked", return_value=False),
                   patch.object(P, "detect_surface", return_value=P.SURFACE_REEL),
                   patch.object(P, "_clear_stray_draft"),
                   patch.object(P, "clear_composer_popup"),
                   patch.object(P, "find_reel_like_point", return_value=(1006, 1496)),
                   patch.object(P, "_react_reel", return_value="react-failed:no-tray")]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)
        with patch.object(P, "_scroll_like_into_clear") as scroll, \
                contextlib.redirect_stdout(io.StringIO()):
            P.react(phone, "love")
        scroll.assert_not_called()


class LongPressTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        path = os.path.join(self.tmp.name, "ui_geometry.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"PHONE|720x1600|post": {"like": [0.16, 0.66], "long_press": 3.9,
                                               "misses": 0, "updated": "2026-11-14 21:28:34"}}, fh)
        patcher = patch.object(P, "GEOM_FILE", path)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = patch.object(P, "_geom_cache", None)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.path = path

    def phone(self):
        phone = Phone("<hierarchy/>", size=(720, 1600))
        phone.serial = "PHONE"
        return phone

    def test_a_long_press_that_crept_to_3_9s_is_held_2s_at_most(self):
        self.assertEqual(P.recall_long_press(self.phone(), "post"), P.LONG_PRESS_MAX)

    def test_a_longer_hold_is_never_saved(self):
        P.remember_geometry(self.phone(), "post", like=(115, 1056), long_press=3.3)
        saved = json.load(open(self.path, encoding="utf-8"))
        self.assertEqual(saved["PHONE|720x1600|post"]["long_press"], P.LONG_PRESS_MAX)


class LinksTests(unittest.TestCase):
    GLUED = ("https://www.facebook.com/share/p/1CiUaLY336/"
             "https://www.facebook.com/share/p/1JnE1NBsYP/")

    def test_two_glued_links_are_two_links(self):
        self.assertEqual(P.split_links(self.GLUED),
                         ["https://www.facebook.com/share/p/1CiUaLY336",
                          "https://www.facebook.com/share/p/1JnE1NBsYP"])

    def test_one_link_stays_one(self):
        self.assertEqual(P.split_links("https://l.facebook.com/l.php?u=https://www.facebook.com/reel/42&h=x"),
                         ["https://www.facebook.com/reel/42"])

    def test_the_phones_get_both_links_with_the_same_reaction(self):
        with patch.object(P, "normalize_phone_url", side_effect=lambda url: url), \
                contextlib.redirect_stdout(io.StringIO()):
            targets = P.normalize_targets_for_phones(
                [P.make_target(self.GLUED, reaction="love")])
        self.assertEqual(len(targets), 2)
        self.assertEqual({t["reaction"] for t in targets}, {"love"})

    def test_link_health_rules(self):
        health = P.LinkHealth()
        self.assertFalse(health.failed("L", "a", 1))
        self.assertTrue(health.failed("L", "b", 1))          # two phones
        self.assertTrue(health.is_dead("L"))
        health = P.LinkHealth()
        health.opened("L")
        for phone in "abc":
            self.assertFalse(health.failed("L", phone, 1))   # it opened somewhere
        health.reset()
        self.assertFalse(health.is_dead("L"))


class FakeDevice(Phone):
    serial = "BOX1"


class FirstLinkDoesNotEndThePhoneTests(unittest.TestCase):
    """Link 1 never opens; links 2 and 3 do. Four accounts on one phone."""

    ACCOUNTS = ["Ana", "Ben", "Cy", "Dee"]

    def setUp(self):
        P.begin_run()
        self.addCleanup(P.begin_run)
        self.account = 0
        self.opens, self.reacts = [], []
        self.targets = [P.make_target(u, reaction="like") for u in (
            "https://www.facebook.com/page/posts/111",
            "https://www.facebook.com/page/posts/222",
            "https://www.facebook.com/page/posts/333")]
        bad = self.targets[0]["url"]
        phone = FakeDevice("<hierarchy/>")

        def open_target_post(serial, d, url, attempts=3, fresh=False):
            self.opens.append((self.ACCOUNTS[self.account], url))
            return url != bad

        def process_target(serial, d, tgt, account_num, link_no, n_links,
                           take_screenshots, results):
            self.reacts.append((self.ACCOUNTS[self.account], link_no))
            P._tally(results, link_no, tgt["url"], "reacted")
            return "ok"

        def switch(serial, d, used, state=None):
            used.add(self.ACCOUNTS[self.account].lower())
            for index, name in enumerate(self.ACCOUNTS):
                if name.lower() not in used:
                    self.account = index
                    used.add(name.lower())
                    return True, name, "switched"
            return False, None, "no-available-account"

        for name, value in (
                ("connect_resilient", lambda serial: phone),
                ("ensure_device", lambda serial, d: d),
                ("wake_and_unlock", lambda serial: None),
                ("run", lambda *a, **k: (0, "", "")),
                ("dismiss_system_popup", lambda serial: False),
                ("wait_for_account_block", lambda d, timeout=6: None),
                ("blocked_reason", lambda d: None),
                ("open_target_post", open_target_post),
                ("_process_target", process_target),
                ("switch_to_next_account", switch),
                ("pace", lambda *a, **k: True),
                ("abort_sleep", lambda *a, **k: True),
                ("stop_requested", lambda: False)):
            patcher = patch.object(P, name, side_effect=value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_the_phone_keeps_reacting_and_the_bad_link_is_written_off(self):
        with contextlib.redirect_stdout(io.StringIO()):
            results = P._react_all_saved_accounts("BOX1", self.targets)
        bad = self.targets[0]["url"]
        self.assertNotIn("open-post-failed", results)          # the old "ending this device"
        self.assertIn("all-accounts-done", results)
        self.assertEqual(sorted(self.reacts),
                         sorted((a, n) for a in self.ACCOUNTS for n in (2, 3)))
        tried = [a for a, url in self.opens if url == bad]
        # gate (2 rounds) per account until 3 healthy accounts failed it, then
        # never again - instead of 6 rounds and the end of the phone.
        self.assertEqual(tried, ["Ana", "Ana", "Ben", "Ben", "Cy", "Cy"])
        self.assertTrue(P.LINK_HEALTH.is_dead(bad))


class PhoneScreenTests(unittest.TestCase):
    def test_an_unlocked_phone_is_never_swiped(self):
        unlocked = ("mKeyguardDrawComplete=true\n  mKeyguardOccluded=false\n"
                    "  isStatusBarKeyguard=false\n  mKeyguardShowing=false\n")
        swipes = []

        def run(args, serial=None, timeout=60):
            if args[:3] == ["shell", "input", "swipe"]:
                swipes.append(args)
            if args == ["shell", "dumpsys", "display"]:
                return 0, "mScreenState=ON", ""
            if args == ["shell", "dumpsys", "window"]:
                return 0, unlocked, ""
            return 0, "", ""

        with patch.object(P, "run", side_effect=run), \
                patch.object(P, "collapse_shade"), \
                patch.object(P, "abort_sleep", return_value=True), \
                patch.object(P, "stop_requested", return_value=False):
            P.wake_and_unlock("BOX1")
        self.assertEqual(swipes, [])

    def test_miui_guard_then_usb_popup_are_closed_with_their_own_keys(self):
        screens = ["  mCurrentFocus=Window{1 u0 ScreenOnProximitySensorGuide}\n",
                   "  mCurrentFocus=Window{2 u0 com.android.settings/"
                   "com.android.settings.Settings$UsbDetailsActivity}\n",
                   "  mCurrentFocus=Window{3 u0 com.facebook.lite/x}\n"]
        keys = []

        def run(args, serial=None, timeout=60):
            if args == ["shell", "dumpsys", "window"]:
                return 0, screens[min(len(keys), 2)], ""
            if args[:3] == ["shell", "input", "keyevent"]:
                keys.append(args[3])
            return 0, "", ""

        with patch.object(P, "run", side_effect=run), patch.object(P.time, "sleep"), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(P.dismiss_system_popup("BOX1"))
        self.assertEqual(keys, ["KEYCODE_VOLUME_UP", "KEYCODE_BACK"])

    def test_a_1080px_reel_rail_is_recognised(self):
        rail = [node("view.ViewGroup", (932, y, 1080, y + 176)) for y in (1408, 1606, 1804)]
        rail.append(node("view.ViewGroup", (932, 2002, 1080, 2134)))
        phone = Phone(screen(rail, width=1080, height=2340), size=(1080, 2340))
        self.assertEqual(len(P._reel_action_stack(phone, trust_reel=True)), 4)
        self.assertEqual(P._scaler(Phone("<hierarchy/>", size=(720, 1612)))(140), 140)


if __name__ == "__main__":
    unittest.main()
