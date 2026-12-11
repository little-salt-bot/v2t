"""Cohere Transcribe 2 Nano, loaded once and run in process. No network at run time."""

from __future__ import annotations

import os
import threading
from typing import Any

import numpy as np

from .config import Settings


def pick_device(requested: str) -> str:
    import torch

    if requested != "auto":
        return requested
    if torch.cuda.is_available():
        return "cuda"
    if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


class Engine:
    """Loads the model on first use, then transcribes 16 kHz mono float32 arrays."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._lock = threading.Lock()
        self._processor: Any = None
        self._model: Any = None
        self.notes: list[str] = []

    def log_note(self, message: str) -> None:
        self.notes.append(message)

    def load(self) -> None:
        if self._model is not None:
            return
        import torch
        from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

        device = pick_device(self.settings.device)
        dtype = torch.float32 if device == "cpu" else torch.bfloat16
        processor = AutoProcessor.from_pretrained(self.settings.model)
        model = AutoModelForSpeechSeq2Seq.from_pretrained(
            self.settings.model, dtype=dtype
        ).to(device)
        model.eval()

        if device == "cpu" and self.settings.quantize != "off":
            # int8 on Linear layers only; the convolutions stay float32, which keeps
            # the encoder stable. Ceiling: dynamic quantization, not static calibration.
            import torch.ao.quantization as quant

            model = quant.quantize_dynamic(model, {torch.nn.Linear}, dtype=torch.qint8)
            self.log_note("int8 dynamic quantization on CPU")
        torch.set_num_threads(max(1, (os.cpu_count() or 4) - 0))
        self._processor, self._model = processor, model
        self.device = device

    def transcribe(self, samples: np.ndarray) -> str:
        import torch

        with self._lock:
            self.load()
            audio = np.asarray(samples, dtype=np.float32)
            inputs = self._processor.apply_transcription_request(
                audio,
                language=self.settings.language,
                transcript_mode=self.settings.transcript_mode,
            )
            inputs = inputs.to(self._model.device, dtype=self._model.dtype)
            with torch.inference_mode():
                output = self._model.generate(**inputs)
            text = self._processor.decode(
                output,
                skip_special_tokens=True,
                audio_chunk_index=inputs["audio_chunk_index"],
            )
        return (text[0] if text else "").strip()
