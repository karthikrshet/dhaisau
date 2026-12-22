# What companies allow

Read on 22 December 2026. This is our reading, not legal advice. Terms change, so read them again before every run.

| Company | What we found | What dhaisau does |
| --- | --- | --- |
| Sarvam | [Section 10.5(a)](https://www.sarvam.ai/terms-of-service) forbids using the service or its output to train, **test** or improve any AI system without written permission. It says nothing specific about publishing test results. | Runs stay private. Nothing is published until written permission is on record. |
| ElevenLabs | The [prohibited use policy](https://elevenlabs.io/use-policy) forbids using the service or its output to research or develop competing products. We could not read every section of it, so treat the rest as unknown. | The same: ask first. |
| Whisper, IndicConformer | Open models under the MIT licence. | Free to test and to publish. |

Two rules follow, and the code keeps both:

1. `dhaisau board --publish` refuses a company's results until `DATA/permissions.json` names the permission:
   ```json
   { "sarvam": "Email from NAME, 5 January 2027: may test saaras:v4 and publish the results" }
   ```
   Write down only what you really have. Keep the email itself somewhere safe.
2. Training files are made from the sentences volunteers read. A company's answers are never used for training.

## Asking

> Subject: Permission to test your speech model on spoken amounts of money
>
> Hello,
>
> I maintain dhaisau, an open-source test of one narrow thing: when someone says an amount of money in Hindi or Kannada, is the right amount heard? "Dhai sau" heard as "dhai hazaar" is one wrong word, and ten times the money.
>
> Your terms ask for written permission before your service is used to test an AI system, so I am asking before running anything for publication. May I test MODEL on about 1,000 short recordings, made with consent, and publish the results with the method and the raw answers?
>
> You would see your results at least a week before anyone else and could point out errors. Your output would not be used to train anything.
>
> The method and all code: https://github.com/karthikrshet/dhaisau
>
> Thank you,
> YOUR NAME
