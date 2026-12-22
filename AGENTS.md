# Working on dhaisau with a coding agent

- Setup: `pip install -e ".[dev]"`. Checks: `pytest`, `ruff check .`, `mypy`, `python scripts/cross_check.py`.
- The library has no runtime dependencies. Keep it that way.
- This code judges other people's models. When unsure, the parser must say "unclear", never guess.
- An unknown word next to an amount must stay visible. Do not skip it silently.
- Expected amounts in tests are facts about a language. Do not change one to make a test pass.
- Do not add results, scores or claims about any company's model without the raw answers behind them.
- Never commit audio, names, account numbers or API keys.
- `board --publish` must keep refusing computer voices, unconfirmed mistakes and companies without permission. Do not add a way around it.
- The guard pays only after a plain yes to the amount it just read back. Any change needs a new case in `tests/test_guard.py`.
- If the consent form changes in meaning, change its version in `site/record/words.js` and `src/dhaisau/collect.py` together, in all three languages.
- Browser check: `python scripts/make_sheets.py && python scripts/try_page.py` (needs Chrome and playwright).
