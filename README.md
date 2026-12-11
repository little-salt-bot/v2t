# v2t

Live dictation for Windows, macOS and Linux. Hold or tap a key, talk, and the words appear in whatever
window has focus. The model runs on your machine. No account, no key, no network at run time.

- Model: `CohereLabs/cohere-transcribe-2.0-nano`, 450M params, Apache 2.0, 14 languages.
- Text appears phrase by phrase, about half a second after you pause.
- Replacement list for acronyms and names, editable live in the settings window.

## Install

Python 3.11 or newer.

```bash
git clone https://github.com/little-salt-bot/v2t.git
cd v2t
python -m venv .venv
# Linux CPU wheels are smaller; macOS and Windows work without the index flag
.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install -e .
.venv/bin/v2t run
```

First run downloads about 1 GB of weights into the Hugging Face cache. After that, the app needs no network.

Optional system packages:

- Linux: `sudo apt install libportaudio2` for audio capture; `xdotool` on X11 if typing misbehaves.
- macOS: grant **Microphone** and **Accessibility** permission to the terminal or the app bundle.
- Windows: nothing extra.

## Use it

1. `v2t run` and leave it in a terminal, or start it at login.
2. Tap the hotkey (`Ctrl+Alt+Space` by default) and speak. Tap again to stop, or on Windows and macOS use
   the taskbar/dock menu later.
3. The text is typed into the focused window.

`mode = "push_to_talk"` in the config makes it hold-to-talk instead of tap-to-toggle.

## Settings window

```bash
.venv/bin/v2t settings
```

- **Replacement list** — add, edit, delete rows, then Save. The running app reloads within a second, so
  the next phrase uses the new rules. No restart.
- **Engine** — language, transcript mode, hotkey, key mode, output mode, silence threshold.
- **Test the rules** — type a sentence, see the output, without speaking.

Rules are one-pass and longest-first:

```toml
[[rule]]
from = "see eye ay"
to = "CIA"

[[rule]]
from = "github"
to = "GitHub"
case_sensitive = true
```

`whole_words` defaults to true, so `cat` does not touch `category`. Replacement text is literal, so `$1`
stays `$1`.

## Why the replacement list is text level

Changing the weights needs paired audio and text, GPU hours, and a redeploy per edit. A text list is
deterministic, instant, and editable while the app runs. If the model mangles a word badly, add the
mangled spelling as the `from` side. The text layer absorbs it.

## Commands

| Command | What it does |
| --- | --- |
| `v2t run` | Listen for the hotkey |
| `v2t settings` | Open the settings window |
| `v2t replace --file notes.txt` | Apply the rules to text, no microphone |
| `v2t devices` | List input devices |
| `v2t paths` | Show config, rules and data paths |

## Files

| Platform | Config and rules |
| --- | --- |
| Linux | `~/.config/v2t/` |
| macOS | `~/Library/Application Support/v2t/` |
| Windows | `%APPDATA%\v2t\` |

## How the live part works

1. `sounddevice` delivers 30 ms blocks at 16 kHz mono.
2. The segmenter starts a phrase when loudness crosses `silence_db` and ends it after `silence_ms` of
   quiet, keeping about 200 ms of pre-roll so first syllables are not clipped.
3. Each finished phrase goes to the engine. The transcript is cleaned by the rule list and typed.
4. A segment stops at `max_segment_s` (30 s default) so a long monologue still flows.

Text is committed per phrase, not per word. Committing half-typed words means retracting characters from
another application, which is unreliable on all three platforms. Half a second per phrase is the trade.

## Measured

Xeon E3-1200 v3, CPU only, no GPU, `cohere-transcribe-2.0-nano` with int8 dynamic quantization:

| Case | Before tuning | After tuning |
| --- | --- | --- |
| 45 s clip, one pass | 2.0x real time | **3.0x real time** |
| Live preview lag | 0.92 s | **0.54 s** (max 0.69 s) |
| Phrase end to text typed | 7.0 s | **3.9 s** (median 3.7 s) |
| Model load | 5.0 s | 6.4 s |

Tuning that produced it: `max_segment_s = 5`, `silence_ms = 250`, `quantize = auto`
(int8 on Linear layers, convolutions stay float32). A 450 ms pause made the commit lag worse
(4.4 s), so it stays at 250 ms.

This hardware is the floor: 45 s of audio takes 55 s of wall clock, so the machine is saturated.
On a modern laptop the commit lag should land near 1 to 2 s. The remaining structural fix is to run
the engine in its own process so capture never waits on decode.

## Tests

```bash
.venv/bin/pytest
```

Covers the replacement engine, the segmenter, and config round-tripping. `TESTING.md` explains what needs
real hardware.

## Status

| Part | State |
| --- | --- |
| Capture, segmenter, replacement, config | working, tested |
| Engine wrapper around transformers | **verified**: 10 s sample → correct text, 4.6x real time on a Xeon E3 CPU |
| Global hotkeys | written, untested on macOS and Windows here |
| Settings window | written, not run headless |
| Signed installers | not built yet, plan in `project_plan.md` |

## Live preview

While you talk, the last three seconds are re-transcribed about once a second and painted in a
borderless always-on-top strip near the bottom of the screen. The strip never takes focus, so the window
that will receive the text keeps it. When a phrase closes, the full-quality pass replaces the preview text
with the real transcript, and that transcript is typed into the application.

Two guards, both learned from real audio:

- Previews under two seconds are skipped. Shorter windows make the language detector guess, and it guessed
  Japanese on English speech.
- A preview whose writing system disagrees with the last good phrase is dropped.

Preview refresh depends on CPU. On a Xeon E3 with no GPU it lands every four to six seconds. True
word-by-word needs a streaming model; see `project_plan.md`.

### Exit chatter

On Linux a Tk window owned by a worker thread can print `Tcl_AsyncDelete: async handler deleted by the
wrong thread` during shutdown. It happens after the process is done, changes no behaviour, and disappears
when Tk owns the main thread. Documented, not yet fixed.
