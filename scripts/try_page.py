"""Go through the recording page like a volunteer, in a real browser with a pretend microphone, and import the result.

Needs Chrome and ``pip install playwright``. With ``--pictures FOLDER`` it also takes screenshots.
"""

from __future__ import annotations

import argparse
import functools
import http.server
import math
import sys
import tempfile
import threading
import wave
from array import array
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

from dhaisau.collect import Store
from dhaisau.prompts import sheet

ROOT = Path(__file__).parent.parent


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_: object) -> None:
        pass


def microphone(path: Path) -> None:
    with wave.open(str(path), "wb") as file:
        file.setparams((1, 2, 48_000, 0, "NONE", ""))
        file.writeframes(array("h", [int(9000 * math.sin(n / 20) * (0.6 + 0.4 * math.sin(n / 5000))) for n in range(48_000 * 4)]).tobytes())


def volunteer(page: Page, url: str, language: str, sheet_number: int, folder: Path, pictures: Path | None, sentences: int) -> Path:
    errors: list[str] = []
    asked: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.on("request", lambda r: asked.append(r.url))
    page.goto(f"{url}/record/?lang={language}&ui={language}&sheet={sheet_number}")
    page.wait_for_selector("form")
    page.evaluate("document.fonts.ready")
    if pictures:
        page.screenshot(path=pictures / f"consent-{language}.png")
    page.click("button[type=submit]")
    assert page.locator("form").count() == 1, "started without consent"
    for box in ("adult", "record", "publish", "services"):
        page.check(f"[name={box}]")
    page.select_option("[name=region]", "Karnataka")
    page.select_option("[name=age]", "18-25")
    page.select_option("[name=place]", "home")
    page.click('#tongues [data-ui="en"]')
    assert page.is_checked("[name=publish]"), "changing the language lost the answers"
    assert not page.is_checked("[name=train]")
    page.click(f'#tongues [data-ui="{language}"]')
    page.click("button[type=submit]")
    prompts = sheet(language, 40, sheet_number)  # type: ignore[arg-type]
    for n, prompt in enumerate(prompts):
        page.wait_for_selector(".prompt")
        assert page.inner_text(".prompt") == prompt.text
        if n < sentences:
            if n == 0:
                page.click("#go")
                page.wait_for_timeout(150)
                page.click("#go")
                page.wait_for_selector(".alert")  # too short, so it asks again
            page.click("#go")
            page.wait_for_timeout(1300)
            if pictures and n == 3:
                page.screenshot(path=pictures / f"recording-{language}.png")
            page.click("#go")
            page.wait_for_selector("audio")
        page.click("#next")
    page.wait_for_selector("#save")
    if pictures:
        page.screenshot(path=pictures / f"done-{language}.png")
    with page.expect_download() as download:
        page.click("#save")
    out = folder / download.value.suggested_filename
    download.value.save_as(out)
    assert not errors, errors
    strangers = [a for a in asked if not a.startswith((url, "blob:", "data:"))]
    assert not strangers, f"the page spoke to {strangers}"
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pictures", type=Path)
    parser.add_argument("--sentences", type=int, default=6)
    args = parser.parse_args()
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT / "site")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    with tempfile.TemporaryDirectory() as name, sync_playwright() as play:
        folder = Path(name)
        microphone(folder / "mic.wav")
        browser = play.chromium.launch(channel="chrome", args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
                                                               f"--use-file-for-fake-audio-capture={folder / 'mic.wav'}"])
        store = Store(folder / "data")
        for number, language in enumerate(("kn", "hi"), 1):
            context = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, permissions=["microphone"], accept_downloads=True)
            pack = volunteer(context.new_page(), url, language, number, folder, args.pictures, args.sentences)
            context.close()
            speaker, kept, refused = store.add(pack)
            assert len(kept) == args.sentences, refused
            assert not refused, refused
            assert [c.rupees for c in kept] == [p.rupees for p in sheet(language, 40, number)[: args.sentences]]  # type: ignore[arg-type]
            assert (speaker.publish, speaker.services, speaker.train, speaker.read_in) == (True, True, False, language)
            print(f"{language}: {len(kept)} clips recorded, saved and imported")
        assert store.problems() == []
        browser.close()
    server.shutdown()


if __name__ == "__main__":
    main()
    sys.exit(0)
