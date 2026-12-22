# Plan

Each phase ends with something that works alone. If a phase misses its test, it is fixed before the next one starts.

| Phase | What | It is done when |
| --- | --- | --- |
| **1. Money words** | lexicon, parser, speaker, scorer, prompt sheets | every whole number to 99,999 survives a round trip in every supported script, and a native speaker has reviewed each word list |
| **2. Voices** | consent form, recording page, checks | 20 speakers and 1,000 clips, each heard by a second person, split by speaker |
| **3. Runner** | adapters for Sarvam, ElevenLabs and open models | one command runs a model over the test set, resumes after a crash, and refuses to go past a spending limit |
| **4. Scoreboard** | public page and written method | a stranger can rerun an open model and get the same score |
| **5. A better open model** | fine-tuning with NVIDIA NeMo or similar | it beats its own starting point on unseen speakers, by more than the margin of error, or we publish that it did not |
| **6. Payment guard** | a voice agent on SandPay that confirms before paying | in the noisy test set, no wrong amount is paid without the caller having confirmed it |

## Dates

| By | Goal |
| --- | --- |
| 27 December | phase 1 released |
| 3 January | first 10 speakers recorded |
| 8 January | runner working with three models |
| 12 January | a small, clearly labelled preview of the scoreboard |
| February | full test set and phase 5 |

A preview with ten speakers is a preview. It will say so at the top, and it will not rank anyone.

## Risks

| Risk | What we do |
| --- | --- |
| The parser is wrong and a model takes the blame | every "wrong amount" is listened to by a person before it is published |
| Too few speakers, all from one place | show speaker counts beside every score, and recruit by region |
| Clean recordings make everyone look good | phone audio, street noise and fast speech are separate, required groups |
| A company disagrees with a result | raw answers and code are public. Each company is told before publication and can point out errors |
| A service's terms forbid publishing results | terms are read before phase 3, and a service that forbids it is left out |
| Costs grow | hard spending limit in the runner, and raw answers are never bought twice |
