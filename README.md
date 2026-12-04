# FBVenoison 3.0 — fleet command

FBPoison and the bundled FBVenom run in separate processes, each restricted to
its assigned devices. FBPoison handles reactions; FBVenom includes Comments,
Comment to Comment workspaces, and its own AI settings. The hub uses the current
bundled Python sources, imported unchanged from
[`kaneki654/FBVenom`](https://github.com/kaneki654/FBVenom) (version 1.1.14,
commit `03af108e5e4a01e1d087706d51e916461e580b43`).
The imported app includes the current Venom interface, LAN/server backup, USB
internet, phone-box fixes, diagnostics, and its updater. Explicit executable overrides take priority; packaged
launches otherwise prefer apps shipped beside the hub over legacy home folders.

![Dashboard with a sample fleet](docs/dashboard-preview.png)

## Run

```bash
python fbvenoison.py
```

The existing access key still applies. Install PyQt6 for the hub, and the child
apps' dependencies (including uiautomator2, adbutils and Pillow) for source
launches. Install Android platform-tools and keep `adb` on PATH, or set
`ADB_PATH` to one shared ADB binary for the whole suite.

FBPoison credentials stay in ignored `FBPoison/poison_private.json` beside the
app. Copy `poison_private.example.json` for a fresh installation, or set
`GROQ_API_KEY` and `FBPOISON_UPDATE_TOKEN` in the environment. Private settings,
device captures, logs, and generated binaries are excluded from Git.

Explore the interface without an access key, phones, ADB calls, child launches,
or changes to your saved configuration:

```bash
python fbvenoison.py --demo
```

Preview scanned devices and saved groups without opening the UI or saving:

```bash
python fbvenoison.py --boxes
```

## Devices: 20 / 20, adjustable

The **Device targets** controls default to **20 Poison / 20 Venom**. Set either
target from 0–1000 and click **Rebalance** to apply it. Changing a number saves
the target without moving phones. Rebalance keeps existing ready assignments
where possible, fills vacancies, and leaves surplus ready phones awaiting an
app. If fewer ready phones exist than requested, it shares them proportionally
(30 ready phones for 20/20 gives 15/15). Ready counts exclude offline and
unauthorized devices; their saved destinations remain intact for reconnects.

Select a work section or physical box to see its phones. Select one or more
rows and use **→ Poison**, **→ Venom**, or **Clear app** to move them. Ctrl and
Shift select multiple rows. Individual moves may exceed a target: targets are
planning values, while your manual assignments remain authoritative until you
choose Rebalance again. Search filters the table without changing assignments.

Stop affected apps before moving their phones. Stop both apps before
rebalancing. Every rebalance saves a `boxes.before-realignment-*.json` backup
before committing the new assignment. Failed saves leave the previous live
assignment intact. Targets, manual choices, physical groups, and motion
preferences persist in `boxes.json` (`FBVENOISON_CONFIG` overrides its path).

## Physical phoneboxes

Capture one physical box at a time using **Rescan** or F5. A named box appears
immediately, fills to 20 members, and keeps its name/membership across rescans
and unplugging. A fresh cohort of 20 creates a separate box. ADB cannot infer
physical boxes with no USB information when they first appear simultaneously.

Drag a named box onto a work section to move every member, including currently
disconnected members. With a box selected and no rows selected, the footer's
**Box →** buttons do the same. **Mixed** means members have different app
assignments. Double-click a name or use **Rename** to rename it.

**Split by physical box** routes whole captured boxes alternately to Poison and
Venom. This preserves physical-box boundaries; **Rebalance** instead follows
the requested device counts and may split a physical box between apps.

For a mistaken capture, keep only the intended physical box powered on, select
it, and use **Re-align this box**. The hub backs up the configuration before
replacing that physical group's membership with the current scan (1–20
phones). Ordinary rescans do not discard disconnected members.

## Reacting and commenting: what changed (December 2026)

Measured on the fleet's own FBPoison debug folder (1,749 files, Aug–Nov 2026)
and on a box of eight Redmi 9 phones.

**FBPoison (reactions)**

- **The comment box is never taken for the Like button.** 552 react failures
  were `no-tray`. On 119 of them, the quick-emoji strip Facebook Lite shows over
  the comment box (8 equal cells, ❤️🙌🔥👏😢😍😮😂) had been taken for the post's
  Like row. Its first cell, the red heart, was long-pressed as "Like", which
  *types* a heart, so the retry left "❤️❤️" in the comment box. A Like row now has
  at most 4 controls, and nothing level with or below the comment box (or the
  strip above it) counts. Remembered Like spots there are refused, and a stray
  draft is cleared before reacting.
- **Pop-ups over the comment box are never pressed** (2.0.16). Facebook Lite raises
  suggestion bars right above the comment box, exactly where the Like row and the
  reaction box appear: the quick-emoji strip (8 cells, 119 real screens) and sticker
  suggestions (6 stickers plus a close button; pressing a sticker posts it). Any
  such bar is recognized, nothing inside it is ever pressed (no Like, no reaction,
  no swipe start), sticker suggestions are closed with their own close button, the
  emoji strip only through Back when the keyboard is open, and the run reacts
  above them. If a react on a post still fails because the Like button is covered
  or its reaction box never showed, Poison scrolls the post down in small steps
  until the Like button sits clear of the bar, then tries once more (2.0.17). It
  stops when the post stops moving, and reels and videos are never scrolled.
- **The reaction box check ignores other apps.** Launcher icons passed it on 39
  non-Facebook screens, and the next tap opened an app. Only Facebook Lite's own
  pictures above the comment box count now.
- **The long-press stays at most 2 seconds.** It used to grow by 0.2 s after each
  miss and get saved, reaching 3.9 s; 33 of 71 learned entries were above 1.5 s.
- **One bad link can't stop a phone.** A first link that wouldn't open used to
  end the phone ("could not reach the post after 6 tries"), with zero reactions.
  Now the next link is tried, links pasted together are split, a link that never
  opens is written off for the run after failing on 2 phones (or 3 times on one
  phone), and each link gets 2 rounds per account instead of 5.
- **Phones aren't swiped by mistake.** The screen-lock check counted words that
  also appear on an unlocked phone, so it could swipe up through the open post
  before every open and reaction. It now checks the actual values, as FBVenom does.
- **Any phone box:** sizes are judged by screen density (1080-px phones), MIUI's
  hidden "Don't cover the earphone area" screen and its "Use USB for" pop-up are
  closed, and a phone whose USB link hangs is reconnected.

**FBVenom (comments)** is bundled at 1.1.13, with glued-link splitting, the
dead-link breaker, MIUI's hidden screen, and comments verified with the keyboard
still up.

## Fusion interface

The generated logo combines a venomous serpent and poison droplet. The login
screen, window icon, and dashboard share it. The generated green-and-violet
liquid background scales to the window and animates with slow drift, light,
and droplets. Use **Motion on/off** to pause it; animation pauses while hidden
and stops repainting while minimized. A resizable sidebar and scrolling
controls support compact windows down to 960 × 720.

Generated image sources and prompts are recorded in
[`assets/branding/SOURCES.md`](assets/branding/SOURCES.md).

## Suite updater

Open **Updates** and click **Check for updates**. Every installation checks
`https://github.com/kaneki654/FBVenoison/releases/latest/download/manifest.json`,
which always points at the newest published release, so there's no address to
type or change, and it isn't shown in any settings. An address saved by an
older build is ignored. `FBVENOISON_UPDATE_URL` overrides it for testing only,
and `FBVENOISON_UPDATE_DIR` changes where packages are staged.

The manifest names the release package and its SHA-256:

```json
{
  "version": "3.0.1",
  "url": "https://github.com/kaneki654/FBVenoison/releases/download/v3.0.1/FBVenoison-3.0.1.zip",
  "sha256": "<64 hexadecimal characters>",
  "notes": "What changed."
}
```

**Download release** stages only a SHA-256-verified package in `updates/` beside
`boxes.json`; partial or corrupt downloads are discarded. Stop both apps, keep
your local settings, install the package and restart. The updater never
replaces or runs files in a running suite. FBVenom checks its own
`releases/latest` manifest the same way, also with no address in its settings.

**Publishing a release:** bump `VERSION` in `version.py`, push to `main`, then
run the **Windows suite build** workflow with **publish** ticked (and optional
notes). After the build and every test pass, it zips the suite with
`tools_publish_suite.py` (private files such as `boxes.json`, keys and accounts
are never packaged), writes `manifest.json`, and publishes both as the newest
GitHub Release, which every installation then sees.

## Rebuild and register on Windows

Run this in Windows PowerShell or PowerShell 7:

```powershell
.\rebuild_windows.ps1 -Launch
```

The script **installs or updates regular Python 3.14 x64 first**, using WinGet
or a signature-verified installer from python.org. It selects that interpreter
without relying on a stale PATH, repairs an incompatible `.venv-build`, upgrades
pip/setuptools/wheel, downloads Windows wheels, and installs those wheels
without compiling packages from source. Python 3.15, 32-bit, ARM64 and
free-threaded interpreters are rejected before package installation.

It finds Windows Android platform-tools (or downloads them from Google),
prepares upstream's verified Gnirehtet USB-internet helpers, and rebuilds **FBPoison**, **FBVenom**, and **FBVenoison** into
`release/FBVenoison/`. It packages shared ADB tools with the suite and checks
that all three EXEs and Venom's matching device bridge exist before registering
paths. Close any running app windows before rebuilding their executables.

After successful builds, it saves these **system environment values**:

| Variable | Default value under the project folder |
|---|---|
| `VENOM` | `release\FBVenoison\FBVenom\FBVenom.exe` |
| `POISON` | `release\FBVenoison\FBPoison\fbpoison.exe` |
| `FBVENOISON_VENOM_EXE` | Same path as `VENOM` |
| `FBVENOISON_POISON_EXE` | Same path as `POISON` |
| `FBVENOISON_EXE` | `release\FBVenoison\fbvenoison.exe` |

System registration also refreshes your account's matching values so an older
user-level path cannot shadow the rebuilt apps. System registration requests
Windows administrator approval after building;
Python/build tools run without elevation. Use `-Scope User` to register only
for your account without administrator approval. `-Launch` opens the rebuilt
hub immediately with the new values. Restart an already-open hub to load the
rebuilt applications. FBVenoison recognizes both `VENOM`/`POISON` aliases and
the longer executable variable names, with bundled-file fallback.

```powershell
# Build and register for your account only, then launch.
.\rebuild_windows.ps1 -Scope User -Launch

# Choose Python, tools, and an output folder.
.\rebuild_windows.ps1 -Python 'C:\Python314\python.exe' -PlatformTools 'C:\Android\platform-tools' -OutputDirectory 'C:\Apps\FBVenoison'

# Register an existing completed build without rebuilding.
.\rebuild_windows.ps1 -RegisterOnly -OutputDirectory 'C:\Apps\FBVenoison'

# Build only, without changing persistent environment values.
.\rebuild_windows.ps1 -SkipRegistration
```

`-SkipPythonUpdate` uses an already-installed supported interpreter (useful in
CI). `-SkipDependencyInstall` reuses a valid build environment without installing
packages again. Leave both off when repairing a failed build. Pip logs are saved
under `.build-tools/`. `build_windows.ps1` remains a compatible entry point and forwards
the same options. Existing private settings in the output directory are kept;
only empty example configurations are copied for a fresh installation.

A managed FBVenom build emits `FBVenom.suite-bridge.json` beside its EXE; keep
this matching file with the binary. The standalone upstream 1.1.14 EXE does
not include that bridge, so rebuild before using it through a frozen hub.

All 58 imported files are recorded by SHA-256 in `docs/FBVenom-import.json`.
Upstream source, tests, spec and updater stay byte-for-byte unchanged. The hub's
`venom_bridge.py` and `integration/venom_runtime_hook.py` apply device routing,
shared ADB and the existing hub unlock at launch. USB internet discovery is also
limited to Venom's assigned devices. Rebalance, manual device moves and target
counts remain in FBVenoison; Venom keeps its upstream functions and interface.

`FBVenom-suite.spec` delegates to the unchanged upstream spec and adds the
external runtime hook and a hash-bound capability marker. Upstream's own
update/downgrade functions remain available. Installing a standalone upstream
EXE replaces the managed build, so rebuild the suite before using that EXE for
assigned-device sessions through the hub.

The hub's PyInstaller spec embeds the generated assets and updater. Child apps
remain external processes under `FBPoison/fbpoison.exe` and
`FBVenom/FBVenom.exe`; this keeps their identically named `core`/`gui` modules
isolated. The source bootstrap filters each child's `core.list_devices()`.

## Verify

```bash
python tests/run_all.py
```

Tests use temporary settings and fake ADB fleets. They cover flexible targets,
manual moves, physical capture/realignment, drag/drop, isolated child launches,
packaged app resolution, authentication, and verified updater downloads. The
bundled FBVenom also has workspace and live-counting tests in its own folder.
