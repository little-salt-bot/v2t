#!/usr/bin/env python3
"""Benchmark against real audio: yt-dlp a video, transcribe a slice, compare with captions.

    yt-dlp -f bestaudio -x --audio-format wav -o yt.%(ext)s <video-id>
    yt-dlp --write-auto-subs --sub-langs en --skip-download --convert-subs vtt -o yt.%(ext)s <video-id>
    ffmpeg -i yt.wav -ar 16000 -ac 1 -t 45 yt16k.wav
    python scripts/bench_youtube.py yt16k.wav yt.en.vtt 45
"""
import re, sys, time, wave, difflib
import numpy as np
sys.path.insert(0, "/home/cfrybot/v2t")
from v2t.config import Settings
from v2t.engine import Engine

LIMIT = float(sys.argv[3]) if len(sys.argv) > 3 else 45.0
with wave.open(sys.argv[1] if len(sys.argv) > 1 else "/tmp/yt16k.wav", "rb") as w:
    audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
print(f"audio: {len(audio)/16000:.1f}s")

engine = Engine(Settings(device="cpu", transcript_mode="clean"))
t0 = time.perf_counter()
text = engine.transcribe(audio)
elapsed = time.perf_counter() - t0
print(f"\ntranscribed in {elapsed:.2f}s ({len(audio)/16000/elapsed:.1f}x real time)")
print(f"\nTRANSCRIPT:\n{text}")

# reference: auto captions, cues that start before LIMIT
def stamp(value):
    h, m, rest = value.split(":")
    s, ms = rest.split(".")
    return int(h)*3600 + int(m)*60 + int(s) + int(ms)/1000

lines, seen = [], set()
for block in open(sys.argv[2] if len(sys.argv) > 2 else "/tmp/yt.en.vtt", encoding="utf-8").read().split("\n\n"):
    if "-->" not in block:
        continue
    head, *body = block.split("\n")
    start, _, end = head.partition(" --> ")
    if stamp(start.strip()) >= LIMIT:
        continue
    clean = re.sub(r"<[^>]+>", "", " ".join(body)).strip()
    if clean and clean not in seen:
        seen.add(clean)
        lines.append(clean)
reference = " ".join(lines)
print(f"\nREFERENCE (auto captions):\n{reference}")

def words(s):
    return re.findall(r"[a-z0-9']+", s.lower())

ref, hyp = words(reference), words(text)
ratio = difflib.SequenceMatcher(None, ref, hyp).ratio()
matched = sum(block.size for block in difflib.SequenceMatcher(None, ref, hyp).get_matching_blocks())
print(f"\nword overlap: {matched}/{len(ref)} reference words = {ratio*100:.1f}% similarity")
