# Architecture

## The question

When someone says an amount of money in an Indian language, does the machine hear the right number?

Word error rate cannot answer that. "dhai sau" heard as "dhai hazaar" is one wrong word out of two and a payment ten times too large. "ढाई सौ", "dhai sau", "250" and "₹250" share no words at all and are all correct. So dhaisau compares **amounts**, not words.

## The parts

```mermaid
flowchart LR
  subgraph core [Core library, no dependencies]
    L[Lexicon<br/>Hindi, Kannada, English] --> P[Parser<br/>text to amounts]
    L --> S[Speaker<br/>amount to phrases]
    P --> G[Scorer]
  end
  S --> D[Prompt sheets]
  D --> V[Volunteers record]
  V --> C{Consent and<br/>listening check}
  C --> T[(Test set<br/>audio + true amount)]
  T --> R[Runner]
  A[Provider adapters<br/>Sarvam, ElevenLabs, open models] --> R
  R --> H[(Raw transcripts<br/>kept forever)]
  H --> G
  G --> B[Scoreboard]
  G --> F[Fine-tuning on a separate training set]
  P --> Q[Payment guard<br/>confirm before paying]
```

| Part | Job | Phase |
| --- | --- | --- |
| `lexicon` | every number word, spelling and script, with its value | 1 |
| `parse` | find amounts in any text, including mixed languages | 1 |
| `speak` | list the ways an amount is really said | 1 |
| `score` | compare a transcript with the true amount | 1 |
| `prompts` | sheets for volunteers to read | 1 |
| `collect`, `audio`, `review` | consent, recording checks, speaker splits, second listener | 2 |
| `providers` | Sarvam, ElevenLabs, Whisper, or any program that speaks JSON lines | 3 |
| `run` | send audio, store raw answers, resume, stop at a spending limit | 3 |
| `board` | scores, margins, and every reason why a result may not be published yet | 4 |
| `train` | training files for NeMo, from people outside the test | 5 |
| `guard`, `sandpay` | read back, wait for a plain yes, then pay into a local test gateway | 6 |

## Decisions

**1. The parser is rules, not a model.** It judges other models, so it must give the same answer every time, explain itself, and be checkable by a person who speaks the language. A learned judge would add its own mistakes to everyone's score.

**2. One word table for all languages.** People say "five sau", "do thousand" and "five hundred kalisu". Separate parsers per language would need to know where one language stops. A single table does not.

**3. Unclear is an answer.** "do dhai sau" means "two hundred, maybe two fifty". The parser returns a range, not a guess. "two fifty" returns 250 marked as informal. The payment guard depends on this.

**4. Three kinds of wrong.** A *wrong amount* moves the wrong money. A *missed amount* only makes the agent ask again. An *unclear* one is in between. They are never averaged into one number without also being shown apart.

**5. Raw answers are kept.** Services change without notice. Every answer is stored with the date, the model's name and the settings, so a score can be recomputed after a parser fix without paying again.

**6. No speaker is in both training and testing.** Splits are by person, not by recording. Phase 5 may not touch the test set. A part of the test set stays private, to notice models that were trained on the public part.

**7. Every score has a margin.** Results carry 95% intervals, resampled by speaker, because fifty clips from one person are not fifty independent facts. Two models whose intervals overlap are not ranked against each other.

**8. Publishing is refused by default.** `board --publish` lists what stands in the way: computer voices, unheard clips, missing answers, unconfirmed mistakes, or no written permission from a company. None of these can be switched off with a flag.

**9. The guard trusts nobody's hearing.** It never pays on a transcript alone. It reads the amount back and needs a plain yes to that same amount. If the payment service does not answer, the payment counts as unsure and is never sent again by itself.

## Voices are personal data

- Volunteers are adults, agree in writing in a language they read, and can withdraw. Withdrawing removes their audio from the next release.
- Files carry a random speaker number, never a name. We store only what the study needs: first language, region, age band, and whether the place was quiet.
- Prompts never contain real names, account numbers, UPI IDs or OTPs.
- Audio is sent to a speech service only if the volunteer agreed to that as well.
- Interns and employees are asked by someone who does not grade or manage them, and saying no has no effect on them.

## What it will not do

- It is not a general speech benchmark. Good ones exist.
- It does not say which company is "best". It says how often each model got the amount right, in which language, with what noise.
- It never moves real money.

## Layout

```
src/dhaisau/     the library and the command line
site/            the scoreboard and the recording page, no build step
examples/        wrappers for other models
training/        fine-tuning with NeMo
scripts/         checks, computer voices for testing, sheets for the site
tests/           hand-written cases, and round trips over every number
docs/            this file, the plan, the method, and the rules for data
```
