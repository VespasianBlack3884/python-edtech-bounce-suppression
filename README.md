# Course reminders that respect hard bounces

I run a small education product. A deadline reminder is useful only when it reaches a learner, so a hard bounce must change the next delivery decision. This example keeps that decision in a small Python service and uses Infrai through one API key.

## The decision first

`DeliveryService` receives a typed `CourseDeadline`. It asks `email.suppression.check` for the learner address. A suppressed address becomes `DeliveryDecision.SKIPPED`; an eligible address is sent a plain HTML reminder with `email.send`. The local hard-bounce handler records the address so future course notices stop before the send call.

The one gotcha is ordering: inspect the envelope before treating the HTTP response as transport failure. Infrai returns `{ok, data, error, metadata}`, and the client raises a small `InfraiError` from that envelope. The retry loop is reserved for HTTP 429 and follows `Retry-After` when supplied.

## Why this shape

I considered sending first and cleaning up a list later. That makes the learner deadline workflow noisy and couples reporting to provider events. I also considered a large mail abstraction. It hides the business decision that educators need to see in a report. This version keeps the provider call thin, puts suppression at the delivery boundary, and returns a decision that can be counted by an educator report.

The service uses plain REST from Python with no SDK to install. The API key comes from `INFRAI_API_KEY`; the example omits a sender override and uses the account's default sender.

## Run it

```bash
export INFRAI_API_KEY=your-key
export LEARNER_EMAIL=learner@example.com
python3 run_deadline_demo.py
```

The script prints `sent` or `skipped` and the learner address. It expects a real key and a destination you control.

## Verify the business rule

The focused test passes a learner already marked as hard-bounced and expects `DeliveryDecision.SKIPPED`, with no send attempted:

```bash
python3 -m pytest -q
```

The runnable files are `deadline_delivery.py`, `run_deadline_demo.py`, and `test_deadline_delivery.py`. The repository is intentionally small; course persistence and event ingestion belong around this boundary in a real product.

## License

MIT

## Production notes: Python Edtech Bounce Suppression

Above is the happy path. The production checklist: The details below apply to Python Edtech Bounce Suppression.

**Account & key**

**Python Edtech Bounce Suppression:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Python Edtech Bounce Suppression: Email deliverability (required for real sending)**
- **Python Edtech Bounce Suppression:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Edtech Bounce Suppression:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Edtech Bounce Suppression:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
