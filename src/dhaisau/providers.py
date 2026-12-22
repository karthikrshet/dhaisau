"""One small adapter per speech service or model. Each takes a WAV file and returns the raw answer, untouched.

Hosted services need the key in an environment variable. Keys are never written to disk, shown, or sent anywhere
but the service they belong to.
"""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import IO, Any, Protocol

Raw = dict[str, Any]
_MOST_ANSWER = 5_000_000


class ServiceError(Exception):
    """One clip failed. ``fatal`` means that every other clip would fail too, so stop."""

    def __init__(self, message: str, *, fatal: bool = False) -> None:
        super().__init__(message)
        self.fatal = fatal


class Provider(Protocol):
    name: str
    model: str
    hosted: bool

    @property
    def settings(self) -> Mapping[str, str]: ...

    def hear(self, path: Path, language: str) -> Raw: ...

    def close(self) -> None: ...


def text_of(raw: Raw) -> str:
    """The words in any provider's raw answer."""
    for field in ("transcript", "text"):
        if isinstance(raw.get(field), str):
            return str(raw[field])
    raise ServiceError("the answer holds no transcript")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_: Any, **__: Any) -> None:
        return None  # following one would send the key to another address


Opener = Callable[[urllib.request.Request, float], IO[bytes]]


def _open(request: urllib.request.Request, timeout: float) -> IO[bytes]:
    return urllib.request.build_opener(_NoRedirect).open(request, timeout=timeout)  # type: ignore[no-any-return]


def _form(fields: Mapping[str, str], audio: bytes) -> tuple[bytes, str]:
    mark = uuid.uuid4().hex
    parts = [f'--{mark}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items()]
    parts.append(f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="clip.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode())
    return b"".join([*parts, audio, f"\r\n--{mark}--\r\n".encode()]), f"multipart/form-data; boundary={mark}"


class Hosted:
    """A service that takes a form with a file and answers in JSON."""

    hosted = True
    url: str
    header: str
    variable: str
    name: str

    def __init__(self, model: str, settings: Mapping[str, str], *, opener: Opener = _open, sleep: Callable[[float], None] = time.sleep) -> None:
        self.model = model
        self.settings = dict(settings)
        self._key = os.environ.get(self.variable, "").strip()
        if not self._key:
            raise ValueError(f"set {self.variable} to your {self.name} key first")
        self._open = opener
        self._sleep = sleep

    def fields(self, language: str) -> dict[str, str]:
        raise NotImplementedError

    def hear(self, path: Path, language: str) -> Raw:
        body, kind = _form(self.fields(language), path.read_bytes())
        for wait in (1.0, 4.0, 15.0, None):
            request = urllib.request.Request(self.url, body, {self.header: self._key, "Content-Type": kind, "User-Agent": "dhaisau"})
            try:
                with self._open(request, 90) as reply:
                    data = reply.read(_MOST_ANSWER + 1)
                if len(data) > _MOST_ANSWER:
                    raise ServiceError("the answer is far too large")
                raw = json.loads(data)
                if not isinstance(raw, dict):
                    raise ServiceError("the answer is not a JSON object")
                text_of(raw)
                return raw
            except urllib.error.HTTPError as error:
                detail = error.read(300).decode("utf-8", "replace").replace(self._key, "[key]")
                if error.code in {401, 402, 403}:
                    raise ServiceError(f"{self.name} refused the key or the account ({error.code}): {detail}", fatal=True) from None
                if error.code != 429 and error.code < 500:
                    raise ServiceError(f"{self.name} refused this clip ({error.code}): {detail}") from None
                if wait is None:
                    raise ServiceError(f"{self.name} kept failing ({error.code})") from None
                asked = error.headers.get("Retry-After", "") if error.headers else ""
                self._sleep(min(float(asked), 60.0) if asked.isdigit() else wait)
            except json.JSONDecodeError:
                raise ServiceError("the answer is not JSON") from None
            except (urllib.error.URLError, TimeoutError, ConnectionError) as error:
                if wait is None:
                    raise ServiceError(f"could not reach {self.name}: {getattr(error, 'reason', error)}") from None
                self._sleep(wait)
        raise AssertionError("unreachable")

    def close(self) -> None:
        pass


class Sarvam(Hosted):
    """https://docs.sarvam.ai/api-reference/speech-to-text/transcribe"""

    name, url = "sarvam", "https://api.sarvam.ai/speech-to-text"
    header, variable = "api-subscription-key", "SARVAM_API_KEY"

    def __init__(self, model: str | None = None, mode: str | None = None, **more: Any) -> None:
        super().__init__(model or "saaras:v4", {"mode": mode or "transcribe"}, **more)

    def fields(self, language: str) -> dict[str, str]:
        return {"model": self.model, "language_code": f"{language}-IN", **self.settings}


class ElevenLabs(Hosted):
    """https://elevenlabs.io/docs/api-reference/speech-to-text/convert"""

    name, url = "elevenlabs", "https://api.elevenlabs.io/v1/speech-to-text"
    header, variable = "xi-api-key", "ELEVENLABS_API_KEY"

    def __init__(self, model: str | None = None, **more: Any) -> None:
        super().__init__(model or "scribe_v2", {"tag_audio_events": "false", "temperature": "0"}, **more)

    def fields(self, language: str) -> dict[str, str]:
        return {"model_id": self.model, "language_code": language, **self.settings}


class Whisper:
    """OpenAI's open Whisper models on your own processor, through sherpa-onnx. Needs a folder from its releases page."""

    name, hosted = "whisper", False

    def __init__(self, folder: Path) -> None:
        try:
            import sherpa_onnx
        except ImportError:
            raise ValueError("run: pip install 'dhaisau[whisper]'") from None

        def pick(kind: str) -> str:
            found = sorted(folder.glob(f"*{kind}*.onnx"), key=lambda p: ("int8" not in p.name, p.name))
            if not found:
                raise ValueError(f"{folder} holds no Whisper {kind}")
            return str(found[0])

        tokens = next(folder.glob("*tokens.txt"), None)
        if tokens is None:
            raise ValueError(f"{folder} holds no tokens.txt")
        parts = {"encoder": pick("encoder"), "decoder": pick("decoder"), "tokens": str(tokens)}
        self.model = folder.name.removeprefix("sherpa-onnx-")
        self.settings: Mapping[str, str] = {"encoder": Path(parts["encoder"]).name, "decoder": Path(parts["decoder"]).name, "decoding": "greedy", "padding": "29 s"}
        load = sherpa_onnx.OfflineRecognizer.from_whisper
        self._make: Callable[[str], Any] = lambda language: load(  # type: ignore[no-untyped-call, unused-ignore]
            **parts, language=language, task="transcribe", num_threads=os.cpu_count() or 1)
        self._ready: dict[str, Any] = {}

    def hear(self, path: Path, language: str) -> Raw:
        import wave
        from array import array

        if language not in self._ready:
            self._ready[language] = self._make(language)
        with wave.open(str(path)) as file:
            samples = array("h", file.readframes(file.getnframes()))
        stream = self._ready[language].create_stream()
        # Whisper was trained on 30-second windows filled up with silence. Doing that here changes nothing for the model,
        # but without it sherpa-onnx allows only 6 tokens per second of sound, which cuts Hindi and Kannada off mid-word.
        silence = max(0, 16_000 * 29 - len(samples))
        stream.accept_waveform(16_000, [s / 32768 for s in samples] + [0.0] * silence)
        self._ready[language].decode_stream(stream)
        return {"text": stream.result.text}

    def close(self) -> None:
        self._ready.clear()


class Program:
    """Any other model: a program that reads ``{"file", "language"}`` and writes ``{"text"}``, one JSON object per line."""

    name, hosted = "program", False

    def __init__(self, command: str, model: str) -> None:
        self.model = model
        self.settings: Mapping[str, str] = {"command": command}
        self._child = subprocess.Popen(shlex.split(command), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")

    def hear(self, path: Path, language: str) -> Raw:
        assert self._child.stdin is not None
        assert self._child.stdout is not None
        try:
            self._child.stdin.write(json.dumps({"file": str(path.resolve()), "language": language}) + "\n")
            self._child.stdin.flush()
        except OSError:
            raise ServiceError("the program has stopped", fatal=True) from None
        line = self._child.stdout.readline()
        if not line:
            raise ServiceError("the program has stopped", fatal=True)
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            raise ServiceError(f"the program wrote something that is not JSON: {line[:80]!r}", fatal=True) from None
        if not isinstance(raw, dict):
            raise ServiceError("the program must write a JSON object")
        text_of(raw)
        return raw

    def close(self) -> None:
        if self._child.stdin:
            self._child.stdin.close()
        try:
            self._child.wait(10)
        except subprocess.TimeoutExpired:
            self._child.kill()
            self._child.wait()
        if self._child.stdout:
            self._child.stdout.close()
