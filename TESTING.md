# Testing

Automated, runs anywhere:

```bash
pytest            # replacement engine, segmenter, config round-trip
```

Needs hardware, so it is manual:

1. **Audio capture** — needs an input device. `v2t devices` then `v2t run`, speak one sentence, check the
   text appears. Not covered by tests because sounddevice needs a real or virtual device.
2. **Global hotkey** — needs a desktop session. Linux headless CI cannot press keys. Check on each OS:
   tap the hotkey, confirm "listening" then "stopped" in the log, and that text lands in a focused editor.
3. **Typing into the focused window** — needs a window manager. Covered by hand on all three OSes.
4. **Settings window** — needs a display. Logic is importable and unit-testable; the widgets are manual.
5. **Model download** — first run fetches about 1 GB. A CI job can cache the HF directory instead of
   testing the download.

Planned automation: a GitHub Actions matrix that runs `pytest` on Windows, macOS and Linux, plus one
job that transcribes the bundled sample wav with the model and compares the text.
