# v2t

Live dictation for Windows, macOS and Linux. Press a key, talk, and the words appear in whatever window
has focus. The model runs on your machine: no account, no API key, no network after the first download.

- Model: `CohereLabs/cohere-transcribe-2.0-nano`, 450M params, Apache 2.0, 14 languages.
- Live preview strip while you talk, accurate punctuated text when you pause.
- Replacement list for acronyms and names, editable while the app runs.

## Quick start (any OS)

```bash
git clone https://github.com/little-salt-bot/v2t.git
cd v2t
python -m venv .venv
```

Then activate the venv and install. Linux and Windows:

```bash
# Linux
.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install -e .
# Windows (PowerShell)
.venv\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\pip install -e .
# macOS
.venv/bin/pip install -e .
```

Check the machine before the first run:

```bash
v2t doctor
```

Every line should say `ok`. Then:

```bash
v2t run
```

First run downloads about 1 GB of weights. When it prints `ready`, press **Ctrl+Alt+Space**, say one
sentence, press it again. The text is typed into the window that had focus.

## OS setup

### Linux

```bash
sudo apt install libportaudio2          # audio capture
sudo apt install xdotool                # optional, more reliable typing on X11
```

- X11: typing works as-is.
- Wayland: set `output = "clipboard"` in the settings window. Typing needs XWayland.
- No display (ssh, no session): `v2t doctor` will report the keyboard backend as failed. That is correct;
  run it from a desktop session.

### macOS

1. Use Python 3.11 or newer. Check with `python3 --version`. An old `python` (3.9) cannot install
   this project; use `python3.12 -m venv .venv` or similar.
2. Homebrew Python does not include tkinter. The settings window and overlay need it:
   `brew install python-tk@3.13` (match your Python minor version; `python-tk@3.12` for 3.12).
   If `python -c "import tkinter"` fails, the install is incomplete.
3. `python -m venv .venv && .venv/bin/pip install -U pip && .venv/bin/pip install -e .`
4. Run `v2t doctor` from the terminal you will use.
5. On the first `v2t run`, macOS asks for **Microphone** permission. Allow it.
6. Allow **Accessibility** for that terminal app: System Settings → Privacy & Security → Accessibility.
   Without it the text cannot be typed into other apps.
7. If the hotkey does nothing, check System Settings → Privacy & Security → Input Monitoring.

### Windows

1. `python -m venv .venv`, then `.venv\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cpu`
2. `.venv\Scripts\pip install -e .`
3. `.venv\Scripts\v2t doctor`, then `.venv\Scripts\v2t run`.
4. Do not run elevated. A window owned by an administrator will not receive typed text from a normal
   process, and the reverse is also true.

## Using it

| Action | What happens |
| --- | --- |
| Press the hotkey | `listening` appears in the strip; the mic opens |
| Talk | Words appear in the strip about half a second behind you |
| Pause | The strip hides, the phrase is typed into the focused window |
| Press the hotkey again | Recording stops |

- Default hotkey: **Ctrl+Alt+Space**. Change it in the settings window.
- `mode = "toggle"` (default) taps on and off. `mode = "push_to_talk"` records while held.
- Text is committed per phrase, not per word. Editing text you already typed in another app is unreliable
  on all three platforms, so the app waits for a pause.

## Dry run: see the text without typing

To check how it feels before trusting it with a real text field:

```bash
v2t run --stdout
```

- The transcript goes to **stdout**, one line per phrase. Nothing is typed anywhere.
- Timing and status go to stderr, so the text can be piped or logged:

```bash
v2t run --stdout | tee -a dictation.log
v2t run --stdout --no-preview        # no strip either, text only
```

Every committed line is preceded on stderr by `[4.2s audio, 0.9s decode]`, which is the cheapest way to
see whether the machine keeps up.

## Settings window

```bash
v2t settings
```

1. **Replacement list** — Add, Edit, Delete, then Save. The running app reloads within a second, so the
   next phrase uses the new rules. No restart.
2. **Engine** — language, transcript mode, hotkey, key mode, output mode, silence threshold, live preview.
3. **Test the rules** — type a sentence in the box, press Apply, see what the rules would output. No
   microphone needed.

Rules live in `replacements.toml`:

```toml
[[rule]]
from = "see eye ay"
to = "CIA"

[[rule]]
from = "github"
to = "GitHub"
case_sensitive = true

[[rule]]
from = "kuber"
to = "kubernetes"
whole_words = false
```

- All rules run in one pass, longest first, so a phrase beats its own substring and rules cannot rewrite
  each other.
- `whole_words` defaults to true: `cat` does not touch `category`.
- Matching ignores case unless `case_sensitive = true`.
- Replacement text is literal: `$1` stays `$1`.

## Commands

| Command | Purpose |
| --- | --- |
| `v2t run` | Listen for the hotkey |
| `v2t doctor` | Check audio, keyboard, model cache, config |
| `v2t settings` | Open the settings window |
| `v2t replace --file notes.txt` | Apply the rules to text, no mic, no model |
| `v2t devices` | List input devices |
| `v2t paths` | Show config, rules and data paths |

## Files

| Platform | Config and rules |
| --- | --- |
| Linux | `~/.config/v2t/` |
| macOS | `~/Library/Application Support/v2t/` |
| Windows | `%APPDATA%\v2t\` |

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| `v2t doctor` says input device failed | PortAudio missing | `sudo apt install libportaudio2` |
| `v2t doctor` says keyboard backend failed | no desktop session, or no X | run from the desktop, not ssh |
| Hotkey does nothing | another app owns the combo | pick a different hotkey in settings |
| Strip appears, nothing is typed | Accessibility permission (macOS) or elevated-window mismatch (Windows) | grant permission, or run at the same level as the target app |
| Nothing appears on Wayland | pynput types through X11 | set `output = "clipboard"` |
| Text arrives seconds late | CPU cannot keep up | shorten `max_segment_s`, close other work, or accept the preview strip as the live view |
| Wrong language detected | auto-detect on noisy or very short audio | set `language` to your language in settings |
| `Tcl_AsyncDelete ... wrong thread` on exit | Tk window in a worker thread | cosmetic, documented, harmless |
| Model download fails | no network or HF throttling | retry, or set `HF_TOKEN` for higher limits |

## Performance, measured

Xeon E3-1200 v3, CPU only, no GPU, int8 dynamic quantization:

| Case | Result |
| --- | --- |
| Throughput | 3.0x real time |
| Preview lag | 0.54 s (worst 0.69 s) |
| Phrase end to text typed | 3.9 s (median 3.7 s) |
| Model load | 6.4 s, once |

That machine is saturated: 45 s of audio takes 55 s of wall clock. On a modern laptop expect the commit
lag near 1 to 2 s. The remaining structural fix is to run the engine in its own process so capture never
waits on decode.

## How it works

1. `sounddevice` delivers 30 ms blocks at 16 kHz mono.
2. The segmenter opens a phrase when loudness crosses `silence_db` and closes it after `silence_ms` of
   quiet, keeping 200 ms of pre-roll so first syllables survive.
3. Every ~1 s the last 3 s of audio is re-transcribed and painted in the preview strip. Previews under
   two seconds are skipped, because the language detector guesses on short windows and guessed Japanese
   once on English speech.
4. When a phrase closes, a full-quality pass transcribes it, the rules apply, and the result is typed or
   pasted into the focused window.

## Why the replacement list is text level

Changing the weights needs paired audio and text, GPU hours, and a redeploy per edit. A text list is
deterministic, instant, and editable while the app runs. If the model mangles a word badly, add the
mangled spelling as the `from` side. The text layer absorbs it.

## Tests

```bash
pytest
```

Covers the replacement engine, the segmenter, config round-tripping, and the app wiring with a fake engine.
`TESTING.md` lists what needs real hardware.

## Status

| Part | State |
| --- | --- |
| Capture, segmenter, replacement, config | working, tested |
| Engine | verified on real audio, 92.7% word overlap with YouTube captions |
| Live preview strip | working, headless-tested |
| Settings window | working, not headless-tested |
| Global hotkeys | written, needs a desktop session to verify |
| Installers | not built yet, see `project_plan.md` |
