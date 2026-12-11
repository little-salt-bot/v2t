# v2t

Live dictation for Windows, macOS and Linux. Press a key, talk, and the words appear in whatever window
has focus. The model runs on your machine: no account, no API key, no network after the first download.

- Model: `CohereLabs/cohere-transcribe-2.0-nano`, 450M params, Apache 2.0, 14 languages.
- Live preview strip while you talk, accurate punctuated text when you pause.
- Replacement list for acronyms and names, editable while the app runs.

## Requirements

| Item | Value |
| --- | --- |
| Python | 3.11 or newer |
| Disk | 2 GB free: 912 MB of weights and the rest for torch |
| RAM | 4 GB |
| Network | required once, for the model download |

## Install

Five steps. Run every command from the repository root.

### Step 1: Clone the repository

```bash
git clone https://github.com/little-salt-bot/v2t.git
cd v2t
```

### Step 2: Create the virtual environment

```bash
python3 -m venv .venv
```

`python3` must be 3.11 or newer. Check it with `python3 -V`.

### Step 3: Install the package

Linux and macOS:

```bash
.venv/bin/pip install -U pip
.venv/bin/pip install -e .
```

Windows PowerShell:

```powershell
.venv\Scripts\pip install -U pip
.venv\Scripts\pip install -e .
```

On Linux, install the CPU-only torch wheel first. It saves about 1.5 GB:

```bash
.venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv/bin/pip install -e .
```

On Windows, use the same index with the Windows pip:

```powershell
.venv\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\pip install -e .
```

`pip install -e .` needs pip 21.3 or newer. Step 3 upgrades pip first. If the command fails with
`File "setup.py" or "setup.cfg" not found`, pip is too old.

### Step 4: Install the system packages

Linux:

```bash
sudo apt install libportaudio2
sudo apt install xdotool          # optional, more reliable typing on X11
```

macOS:

```bash
brew install python-tk@3.13
```

The settings window and the overlay use tkinter. Homebrew Python does not include tkinter.
Match the formula to your Python minor version: `python-tk@3.12` for Python 3.12.
Check it with `python3 -c "import tkinter"`.

### Step 5: Verify the install

```bash
.venv/bin/v2t doctor
```

Every line must say `ok`. Fix a failed line before you go on.

## First run

```bash
.venv/bin/v2t run
```

The first run downloads 912 MB of weights. The command prints `ready` when the model is loaded.

Press **Ctrl+Alt+Space**, say one sentence, and press it again. The text is typed into the window that
had focus.

If the download hangs, see [Model download](#model-download).

## Platform setup

### Linux

- X11: typing works as-is.
- Wayland: set `output = "clipboard"` in the settings window. Typing needs XWayland.
- No display: `v2t doctor` reports the keyboard backend as failed. This is correct. Run v2t from a
  desktop session, not from ssh.

### macOS

macOS asks for three permissions. Grant them once.

1. **Microphone**: allow the prompt on the first `v2t run`.
2. **Accessibility**: allow it for the terminal app. Go to System Settings → Privacy & Security →
   Accessibility. Without it v2t cannot type into other apps.
3. **Input Monitoring**: allow it for the terminal app if the hotkey does nothing. Go to System
   Settings → Privacy & Security → Input Monitoring.

### Windows

Do not run v2t as administrator. A window owned by an administrator does not receive text from a
normal process. The reverse is also true.

## Using it

The commands below assume the venv is active. If it is not, use `.venv/bin/v2t` instead of `v2t`.
On Windows, use `.venv\Scripts\v2t`.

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
| `ModuleNotFoundError: No module named '_tkinter'` | Homebrew Python ships no tkinter | `brew install python-tk@3.13`, then recreate the venv |
| `ERROR: File "setup.py" or "setup.cfg" not found` | pip older than 21.3 | `.venv/bin/pip install -U pip`, then retry |
| `OSError: Can't load the model ... pytorch_model.bin` | transformers older than 5.27.0 | `.venv/bin/pip install -U "transformers[torch,audio]>=5.27.0"` |
| Download stops at `reconstructing file` and 0% | the Xet backend stalls | see [Model download](#model-download) |
| `v2t doctor` says input device failed | PortAudio missing | `sudo apt install libportaudio2` |
| `v2t doctor` says keyboard backend failed | no desktop session, or no X | run from the desktop, not ssh |
| Hotkey does nothing | another app owns the combo | pick a different hotkey in settings |
| Strip appears, nothing is typed | Accessibility permission (macOS) or elevated-window mismatch (Windows) | grant permission, or run at the same level as the target app |
| Nothing appears on Wayland | pynput types through X11 | set `output = "clipboard"` |
| Text arrives seconds late | CPU cannot keep up | shorten `max_segment_s`, close other work, or accept the preview strip as the live view |
| Wrong language detected | auto-detect on noisy or very short audio | set `language` to your language in settings |
| `Tcl_AsyncDelete ... wrong thread` on exit | Tk window in a worker thread | cosmetic, documented, harmless |

### Model download

The model is 912 MB. The download needs network once. After it, v2t runs offline.

Try these fixes in order. Stop when the download completes.

1. **Disable the Xet backend.** v2t shows `reconstructing file` and stays at 0% when Xet stalls.

   ```bash
   .venv/bin/pip install -U huggingface_hub
   export HF_HUB_DISABLE_XET=1
   .venv/bin/hf download CohereLabs/cohere-transcribe-2.0-nano
   ```

2. **Turn off iCloud Private Relay.** Go to System Settings → Apple Account → iCloud → Private Relay.
   Private Relay can stall large downloads.

3. **Turn off the VPN or the DNS filter.** Test the connection with `curl`:

   ```bash
   curl -L -o /dev/null "https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano/resolve/main/model.safetensors"
   ```

   The speed must stay above 1 MB/s. If it drops to zero, the problem is the network.

4. **Delete the partial file.** A stopped download leaves a broken cache entry.

   ```bash
   rm -rf ~/.cache/huggingface/hub/models--CohereLabs--cohere-transcribe-2.0-nano
   ```

5. **Check the disk space.** `df -h ~`. The download needs 2 GB free.

Set `HF_TOKEN` to use a Hugging Face token. A token raises the rate limit.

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
