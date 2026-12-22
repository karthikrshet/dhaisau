# Collecting voices

Voices are personal data. Read this whole page before you ask anyone.

## Before the first volunteer

- [ ] A native speaker of Hindi and one of Kannada have read the consent form in `site/record/words.js` and agree that it says what the English says. **This has not been done yet.** Until it is, the page says so and the English text counts. Afterwards, set `REVIEWED` in that file.
- [ ] You know who will hold the recordings, on which computer, and who else can open that folder.
- [ ] You can answer `kartikrshet@gmail.com` within a few days if someone wants to leave.

If you are collecting for a company or a university, ask its lawyer or ethics board too. This page is not legal advice.

## Asking

- Adults only.
- Say that no is a fine answer, and mean it. If you teach, manage or pay someone, let another person ask.
- Give each person their own sheet number, so that everyone reads different sentences:

  `https://karthikrshet.github.io/dhaisau/record/?ui=kn&lang=kn&sheet=1`

  `ui` is the language of the page (`en`, `hi`, `kn`), `lang` the language of the sentences (`hi`, `kn`), `sheet` a number from 1 to 60.
- Look for different ages, states and phones. Ten friends from one college are one kind of voice.

The page uploads nothing. The volunteer gets a zip file and sends it to you. Do not collect it in a public group.

## Taking it in

```bash
dhaisau data add voices/ dhaisau-*.zip       # checks consent, sound and sheet
dhaisau data review voices/                  # makes voices/review.html
dhaisau data decide voices/ decisions.json   # what the listener decided
dhaisau data status voices/
```

The listener must not be the speaker. They answer one question: is this the amount that was said?

Keep `voices/` out of git and out of shared drives, and keep one encrypted copy elsewhere. Delete the zip files once they are in.

## When someone wants to leave

```bash
dhaisau data withdraw voices/ THEIRCODE
dhaisau board voices/ runs/* --publish site  # clears their voice from the public page
```

Delete their zip file and their part of your copies as well, then write back to say it is done.
