"""A local page where a second person listens to each new clip and says whether the amount is right."""

from __future__ import annotations

import html
import json
from pathlib import Path

from .collect import Store

_PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Listen and check</title><style>
body{font:17px/1.5 system-ui;max-width:44rem;margin:2rem auto;padding:0 1rem;color:#1d2433}
li{border-top:1px solid #ccd2dd;padding:1rem 0;list-style:none}ol{padding:0}audio{width:100%}b{font-size:1.25em}
button,input{font:inherit;padding:.5rem .9rem}label{margin-right:1.2rem}</style>
<h1>Listen and check</h1>
<p>For each clip: is this the amount that was <em>said</em>? Choose No if other words were spoken, if it is cut off, or if you
hear a name or a second person. Clips marked No are deleted.</p>
<ol>ROWS</ol><p><label>Your initials <input id="who" maxlength="20"></label> <button id="save">Save decisions</button> <span id="note"></span></p>
<script>
document.getElementById('save').onclick = () => {
  const who = document.getElementById('who').value.trim(), decisions = {};
  for (const i of document.querySelectorAll('input:checked')) decisions[i.name] = i.value === 'yes';
  const note = document.getElementById('note');
  if (who.length < 2) { note.textContent = 'Add your initials first.'; return; }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify({who, decisions})], {type: 'application/json'}));
  a.download = 'decisions.json'; a.click();
  note.textContent = Object.keys(decisions).length + ' decisions saved. Now run: dhaisau data decide FOLDER decisions.json';
};
</script></html>"""


def review_page(store: Store) -> tuple[Path, int]:
    waiting = [c for c in store.clips.values() if not c.checked_by]
    rows = "".join(
        f'<li><p><b>₹{c.rupees:,}</b> &nbsp; <span lang="{c.language}">{html.escape(c.text)}</span></p>'
        f'<audio controls preload="none" src="audio/{html.escape(c.id)}.wav"></audio>'
        f'<p><label><input type="radio" name="{html.escape(c.id)}" value="yes"> Yes</label>'
        f'<label><input type="radio" name="{html.escape(c.id)}" value="no"> No</label></p></li>' for c in waiting)
    page = store.folder / "review.html"
    page.write_text(_PAGE.replace("ROWS", rows), "utf-8")
    return page, len(waiting)


def read_decisions(path: Path) -> tuple[str, dict[str, bool]]:
    raw = json.loads(path.read_text("utf-8"))
    if not isinstance(raw, dict) or not isinstance(raw.get("who"), str) or not isinstance(raw.get("decisions"), dict) \
            or not all(isinstance(v, bool) for v in raw["decisions"].values()):
        raise ValueError(f"{path} was not saved by the listening page")
    return raw["who"], raw["decisions"]
