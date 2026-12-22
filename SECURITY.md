# Security

Please report problems privately through [GitHub's security page](https://github.com/karthikrshet/dhaisau/security/advisories/new), or by email to kartikrshet@gmail.com. You will get an answer within a week.

Most important to us: anything that exposes a volunteer's recording or identity, sends audio or a key to the wrong place, publishes something that was not agreed to, or makes the payment guard pay an amount that was not confirmed.

What is already in place:

- The recording page may only talk to its own address, and uploads nothing.
- Volunteers' files are treated as hostile: sizes are limited, file names from the zip are never used, and the true amounts are worked out again from the sheet number.
- Keys come from environment variables. They are never saved, shown in errors, or sent after a redirect.
- The payment guard has no way to reach a real gateway. `sandpay.py` accepts only this machine and only test keys.
