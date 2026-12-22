<p align="center"><a href="https://karthikrshet.github.io/dhaisau/"><img src="https://raw.githubusercontent.com/karthikrshet/dhaisau/main/docs/img/banner.png" alt="dhaisau: did the machine hear the right amount of money? A caller says dhai sau bhej do. Heard as dhai sau it is 250 rupees. Heard as dhai hazaar it is 2,500 rupees." width="100%"></a></p>

<p align="center">
  <a href="https://github.com/karthikrshet/dhaisau/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/karthikrshet/dhaisau/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/karthikrshet/mcp-kavach"><img alt="Checked by mcp-kavach" src="https://github.com/karthikrshet/dhaisau/actions/workflows/kavach.yml/badge.svg"></a>
  <img alt="Python 3.10 or newer" src="https://img.shields.io/badge/python-3.10%2B-2b1f5c">
  <img alt="No runtime dependencies" src="https://img.shields.io/badge/runtime%20dependencies-0-0f8a62">
  <a href="https://github.com/karthikrshet/dhaisau/blob/main/LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-2b1f5c"></a>
</p>

<p align="center">
  <a href="https://karthikrshet.github.io/dhaisau/">Website</a> ·
  <a href="https://github.com/karthikrshet/dhaisau/blob/main/docs/METHOD.md">How scores are made</a> ·
  <a href="https://github.com/karthikrshet/dhaisau/blob/main/docs/ARCHITECTURE.md">Architecture</a> ·
  <a href="https://github.com/karthikrshet/dhaisau/blob/main/docs/PLAN.md">Plan</a> ·
  <a href="https://github.com/karthikrshet/dhaisau/blob/main/CONTRIBUTING.md">Help</a>
</p>

Voice assistants are starting to move money in India. When someone says *"dhai sau bhej do"* and the machine hears *"dhai hazaar"*, the usual measure counts one wrong word. The caller counts ten times the money.

**dhaisau** is an open test for exactly that, and a guard for voice agents that pay:

- **It understands spoken amounts** in Hindi, Kannada, English and mixtures of them, in any script.
- **It tests speech models** on recordings of real people, by comparing money instead of words.
- **It stops wrong payments**, by reading the amount back and waiting for a plain yes.

## See it work

<p align="center"><img src="https://raw.githubusercontent.com/karthikrshet/dhaisau/main/docs/img/demo.gif" alt="A terminal. First, dhaisau reads paune do hazaar as 1,750 rupees, and says that bhej do sau could be 200 or 100, so ask. Then the guard hears 2,500 rupees, reads it back, is corrected to 250, reads that back, and pays 250 only after a yes." width="860"></p>

Every line is real output. The payment goes to [SandPay](https://github.com/karthikrshet/SandPay), a local test gateway that moves no money.

```bash
pip install git+https://github.com/karthikrshet/dhaisau
dhaisau hear "paune do hazaar rupaye bhej do"
dhaisau guard
```

## Why amounts are hard

| Said | Means | The trap |
| --- | --- | --- |
| sava lakh | ₹1,25,000 | a quarter *more* than one |
| paune do hazaar | ₹1,750 | a quarter *less* than two |
| ಒಂದೂವರೆ ಲಕ್ಷ | ₹1,50,000 | one and a half, in one word |
| ನೂರೈವತ್ತು | ₹150 | the hundred and the fifty join |
| do dhai sau | ₹200 to ₹250 | a range, not a number |
| bhej do sau | ₹200, or ₹100 | *do* means "two", and also "give" |
| dhai baje | no money | half past two |

When there is more than one sensible reading, dhaisau says so. A payment should never rest on a guess.

## How it works

<p align="center"><img src="https://raw.githubusercontent.com/karthikrshet/dhaisau/main/docs/img/how.png" alt="Six steps. People read sentences, with written consent. A second person listens. A model writes what it hears. We compare amounts, not words. Four answers with a margin: right, unclear, missed, wrong. The guard asks before paying." width="100%"></p>

## Use it in your voice agent

```python
from dhaisau.guard import Guard

guard = Guard(pay=my_payment_function, language="hi", limit=2000)

guard.hear("dhai hazaar rupaye bhej do")  # over the limit: refuses
```

```python
guard = Guard(pay=my_payment_function, language="kn")

guard.hear("ಐನೂರು ರೂಪಾಯಿ ಕಳಿಸು")   # "ಐನೂರು, ಅಂದರೆ ₹500. ಕಳಿಸಲಾ? ಹೌದು ಅಥವಾ ಬೇಡ?"
guard.hear("ಹೌದು")                 # now it pays, once
```

A no anywhere wins. "Hmm", silence and "yes, but later" are not a yes. A correction must be confirmed again. If the payment service does not answer, the guard says that it is unsure and never sends the money a second time. The tests go through all 4,680 conversations of up to four turns made from eight awkward sentences: none pays an amount that was not just read back.

The guard is a careful layer, not a certificate. Check it with your own callers before real money depends on it.

Only need the numbers?

```python
from dhaisau import amounts, score

amounts("five hundred kalisu")[0].value         # Decimal('500')
score("dhai hazaar rupaye", expected=250)       # wrong, heard 2500, 10 times too much
```

## Test a speech model

```bash
dhaisau data add voices/ dhaisau-*.zip                                        # check and store recordings
dhaisau run whisper voices/ runs/whisper --model sherpa-onnx-whisper-small    # or sarvam, elevenlabs, your own program
dhaisau board voices/ runs/whisper                                            # grade it
```

<p align="center"><img src="https://raw.githubusercontent.com/karthikrshet/dhaisau/main/docs/img/scoreboard.png" alt="The scoreboard in a practice run with computer voices. Two unnamed models, each with a bar for right, unclear, missed and wrong, and a table by language and kind of amount." width="760"></p>

This picture is a **practice run with a robot voice**, so it says nothing about any model, and the names are left out. dhaisau refuses to publish such a board. It also refuses when a wrong amount was not checked by a person, or when a company has not given [written permission](https://github.com/karthikrshet/dhaisau/blob/main/docs/TERMS.md).

Runs resume after a crash, stop at a spending limit, and keep every raw answer. Details in [RUNNING.md](https://github.com/karthikrshet/dhaisau/blob/main/docs/RUNNING.md).

## Voices, with respect

<p align="center"><img src="https://raw.githubusercontent.com/karthikrshet/dhaisau/main/docs/img/recording.png" alt="The recording page on a phone, in Kannada and Hindi: the consent form, reading a sentence, and the code that a volunteer keeps in case they change their mind." width="100%"></p>

Volunteers read what they agree to in English, Hindi or Kannada. The page uploads nothing: they get a file and decide whether to send it. They choose separately whether their voice may be published, sent to companies, or used for training. No name is kept, and one code removes everything. See [COLLECTING.md](https://github.com/karthikrshet/dhaisau/blob/main/docs/COLLECTING.md).

## Where it stands

| | |
| --- | --- |
| Number words, parser, payment guard | **Ready to try** |
| Recording page, runner, scoreboard, NeMo training script | **Built and tested**, with computer voices |
| Hindi and Kannada reviewed by native speakers | Not yet. [You can help](#help) |
| Recordings of real people | Not yet |
| Results for any company or model | None. We will not publish any before the points above are done |

How we know the word lists are right so far: every whole number below 10,000, and thousands more up to 100 crore, is said and read back in every script. CI also reads 3,999 numbers per language written by [AI4Bharat's independent library](https://github.com/AI4Bharat/indic-numtowords). In Hindi all of them agree. In Kannada every difference that remains is a slip in theirs, listed in [the script](https://github.com/karthikrshet/dhaisau/blob/main/scripts/cross_check.py).

## Help

**You speak Kannada or Hindi?** Run `dhaisau say 1750` and a few others. If you would never say it that way, [open an issue](https://github.com/karthikrshet/dhaisau/issues). That is the most useful thing anyone can do right now.

**You work on speech?** Tell us what is unfair about [the method](https://github.com/karthikrshet/dhaisau/blob/main/docs/METHOD.md) before there are results, not after.

**You write code?** Start with [CONTRIBUTING.md](https://github.com/karthikrshet/dhaisau/blob/main/CONTRIBUTING.md).

---

[MIT](https://github.com/karthikrshet/dhaisau/blob/main/LICENSE) © [Karthik Rajesh Shet](https://github.com/karthikrshet). The Anek typeface on the website is by [Ek Type](https://github.com/EkType/Anek), under the [Open Font License](https://github.com/karthikrshet/dhaisau/blob/main/site/fonts/OFL.txt). Not connected to any speech or payment company.
