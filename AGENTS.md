# Working on dhaisau with a coding agent

- Setup: `pip install -e ".[dev]"`. Checks: `pytest`, `ruff check .`, `mypy`, `python scripts/cross_check.py`.
- The library has no runtime dependencies. Keep it that way.
- This code judges other people's models. When unsure, the parser must say "unclear", never guess.
- An unknown word next to an amount must stay visible. Do not skip it silently.
- Expected amounts in tests are facts about a language. Do not change one to make a test pass.
- Do not add results, scores or claims about any company's model without the raw answers behind them.
- Never commit audio, names, account numbers or API keys.
