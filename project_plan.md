# v2t project plan

Live local dictation for Windows, macOS and Linux, written in Python.

| | |
| --- | --- |
| Model | `CohereLabs/cohere-transcribe-2.0-nano`, 450M, Apache 2.0 |
| Stack | Python 3.11+, torch, transformers, sounddevice, pynput, tkinter |
| Trigger | OS-level global hotkey through pynput |
| Repo | https://github.com/little-salt-bot/v2t (private) |

## Goal

Tap a key, talk, and correct text appears in the focused window within about a second. Acronyms come out
the way the user configured them. Nothing leaves the machine.

## Scope

In:

1. Microphone capture at 16 kHz mono.
2. Local transcription with Cohere Transcribe 2 Nano.
3. Phrase-level live output, typed or pasted into the focused window.
4. A replacement list editable at run time from a settings window.
5. Windows, macOS and Linux from one code base.

Out:

1. Model download inside the app (uses the Hugging Face cache).
2. Word-level timestamps on screen.
3. Auto-update.
4. A tray icon with a menu (a later nicety).
5. Streaming token-by-token output.

## Milestones

| ID | Deliverable | Done when | Target |
| --- | --- | --- | --- |
| M0 | Scaffold: capture, segmenter, engine, replacement, config, settings, hotkeys, tests | `pytest` green, `v2t replace` works | 2026-12-10 — **done** |
| M1 | Engine verified on real audio | sample wav transcribes, text matches the model card | 2026-12-11 |
| M2 | First working dictation on Linux | spoken sentence typed into a text editor | 2026-12-12 |
| M3 | macOS and Windows pass | same test on both, permissions documented | 2026-12-15 |
| M4 | Packaging | single-file builds from each OS, attached to a release | 2026-12-18 |
| M5 | `v1.0.0` | install from a release, no Python required | 2026-12-22 |

## Work breakdown

### M1 — engine

1. Load with `AutoProcessor` and `AutoModelForSpeechSeq2Seq`.
2. `apply_transcription_request(samples, language=..., transcript_mode=...)`, then `generate`.
3. Verify against the model card's sample sentence.
4. Measure latency per 5 s phrase on CPU; record it in the README.

### M2 — Linux dictation

1. Check the segmenter on real speech: no clipped onsets, no half phrases.
2. Confirm typing into a terminal and a browser field.
3. X11 and Wayland: typing needs XWayland, so document clipboard mode.
4. Tune `silence_db` against room noise.

### M3 — macOS and Windows

1. macOS permissions: Microphone and Accessibility, plus the TCC prompts on first run.
2. Windows: keyboard layout independence, no console window when launched from a shortcut.
3. Verify `push_to_talk` on each OS.

### M4 — packaging

1. PyInstaller one-file build per OS. torch makes it large; expect 300 to 600 MB.
2. Cache the model outside the bundle; document the first-run download.
3. GitHub Actions matrix: `windows-latest`, `macos-latest`, `ubuntu-latest`.
4. Publish artifacts on a tag.

## Acceptance criteria

- A 10 s clip transcribes in under 3 s on a 4-core laptop CPU.
- Replacement list applies with no cascade, live, without restart.
- Works offline after the first model download.
- One hotkey, no window in the way, no daemon to babysit.
- No crash when the microphone disappears mid-phrase.

## Risks

| Risk | Impact | Response |
| --- | --- | --- |
| torch bundle size | 300 to 600 MB installer | accept, document; offer a wheels-only install path |
| macOS TCC permission friction | app seems dead | clear first-run instructions and a permission check in the log |
| Wayland typing | no text appears | clipboard mode is the documented path |
| CPU latency on old laptops | laggy dictation | phrase-level commits hide it; int8 dynamic quant if needed |
| Segmenter mistuned | clipped words | make threshold and timings settings, expose in the window |
| transformers API change | engine breaks | pin a floor, verify in CI on each push |

## Open decisions

1. Tray icon with a menu, or terminal only. Default: terminal first, tray at M4.
2. Bundle the model in the installer (adds 900 MB) or download on first run. Default: download.
3. `push_to_talk` or `toggle` as the default. Default: `toggle`.
