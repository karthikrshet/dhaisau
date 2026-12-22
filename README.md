<h1 align="center">dhaisau</h1>
<p align="center"><b>Did the machine hear the right amount of money?</b></p>

<p align="center">
  <a href="https://github.com/karthikrshet/dhaisau/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/karthikrshet/dhaisau/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/karthikrshet/mcp-kavach"><img alt="Checked by mcp-kavach" src="https://github.com/karthikrshet/dhaisau/actions/workflows/kavach.yml/badge.svg"></a>
  <img alt="Zero runtime dependencies" src="https://img.shields.io/badge/runtime%20dependencies-0-2ea043">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

Say *"dhai sau bhej do"* to a voice assistant. It should send ₹250. If it hears *"dhai hazaar"*, it sends ₹2,500.

To the usual measure, word error rate, that is one wrong word out of four. To you it is ten times the money. And *"ढाई सौ"*, *"dhai sau"* and *"₹250"* share no words at all, yet all three are right.

**dhaisau compares amounts, not words.** It is the first part of an open test of how well speech systems hear money in Indian languages.

> **Status: phase 1 of 6.** The library below works. There are no recordings and no results for any company's model yet. See the [plan](docs/PLAN.md) and the [architecture](docs/ARCHITECTURE.md).

## Try it

```bash
pip install git+https://github.com/karthikrshet/dhaisau
```

```console
$ dhaisau hear "paune do hazaar rupaye bhej do"
paune do hazaar rupaye  =  ₹1,750

$ dhaisau hear "bhej do sau rupaye"
do sau rupaye  =  ₹200  (or ₹100: ask)

$ dhaisau say 2500
Hindi: दो हजार पांच सौ / ढाई हजार / do hazaar paanch sau / dhai hazaar
Kannada: ಎರಡು ಸಾವಿರದ ಐನೂರು / ಎರಡೂವರೆ ಸಾವಿರ / eradu saavirada ainooru / eraduvare saavira
English: two thousand five hundred / two and a half thousand
```

```python
from dhaisau import amounts, score

amounts("five hundred kalisu")[0].value         # Decimal('500')
score("dhai hazaar rupaye", expected=250)       # wrong, heard 2500, 10 times too much
```

## Why it is hard

| Said | Means | The trap |
| --- | --- | --- |
| sava lakh | ₹1,25,000 | a quarter *more* than one |
| sava do sau | ₹225 | a quarter more than *two* hundred |
| paune do hazaar | ₹1,750 | a quarter *less* than two |
| ಒಂದೂವರೆ ಲಕ್ಷ | ₹1,50,000 | one and a half, in one word |
| ನೂರೈವತ್ತು | ₹150 | the hundred and the fifty join |
| do dhai sau | ₹200 to ₹250 | a range, not a number |
| bhej do sau | ₹200, or ₹100 | *do* means "two", and also "give" |
| dhai baje | no money | half past two |

When there is more than one sensible reading, dhaisau says so. A payment should never rest on a guess.

## Four answers, never one average

| | |
| --- | --- |
| **right** | the same amount, however it was written |
| **wrong** | a different amount. This one moves the wrong money |
| **unclear** | the right amount is one of several readings, or we met a word we do not know |
| **missed** | no amount heard. The assistant has to ask again |

If the transcript holds a word that dhaisau does not know, it says "unclear" and names the word. A gap in our list is never counted as a model's mistake.

```bash
dhaisau score transcripts.csv   # columns: transcript, rupees
```

## How we know the word lists are right

- Every whole number below 10,000, and thousands more up to 100 crore, is said in Hindi, Kannada and English in every script we support, and read back.
- That alone would miss a wrong word, because one list does both jobs. So CI also reads 3,999 numbers per language written by [AI4Bharat's independent library](https://github.com/AI4Bharat/indic-numtowords). In Hindi all of them agree. In Kannada every difference that remains is a slip in theirs, listed in [the script](scripts/cross_check.py).
- **Still to do:** review by native speakers. Software agreeing with software is not the same as sounding natural.

## Help

**You speak Kannada or Hindi?** Run `dhaisau say 1750` and a few others. If you would never say it that way, or would say it another way, [open an issue](https://github.com/karthikrshet/dhaisau/issues). That is the most useful thing anyone can do right now. More in [CONTRIBUTING.md](CONTRIBUTING.md).

[MIT](LICENSE) © [Karthik Rajesh Shet](https://github.com/karthikrshet)
