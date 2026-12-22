# Contributing

```bash
pip install -e ".[dev]"
pytest && ruff check . && mypy
pip install indic-numtowords==1.1.0 && python scripts/cross_check.py
```

**A word or spelling** goes in `src/dhaisau/lexicon.py`. Put new spellings after the existing ones, because the first one is used when speaking. The tests fail if a spelling could mean two numbers.

**A phrase that is read wrongly** goes in `tests/test_parse.py` first, with the right amount, then fix the parser.

**A new language** needs: words for 0 to 99, the scales, the fraction words people really use, a function in `speak.py`, and one native speaker willing to review it.

**Your voice**: use the [recording page](https://karthikrshet.github.io/dhaisau/record/) only if someone from the project invited you. Never attach a recording to an issue: issues are public for good.

**A mistake in the consent form** in Hindi or Kannada is urgent. Please open an issue even for small things.
