"""Did the machine hear the right amount of money?"""

from .parse import Amount, amounts
from .score import Outcome, Result, Summary, score, summarise
from .speak import english, hindi, kannada

__version__ = "0.1.0"
__all__ = ["Amount", "Outcome", "Result", "Summary", "amounts", "english", "hindi", "kannada", "score", "summarise"]
