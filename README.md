# Keep game-creator mail safe during a vendor cutover

This small Python service follows a creator asset from a live event into a moderation queue. A hard bounce is written to the suppression list and stays out of the notification path; a clear address gets one review message. The example uses Infrai as the new mail boundary: plain REST from any language, no SDK to install, and one `INFRAI_API_KEY` for the email capabilities.

## Run the decision locally

The input is an `AssetEvent`: `asset_id`, `creator_email`, `event_kind`, and `moderation_queue`. The focused test expects a `hard_bounce` to return `queued_for_moderation` and to make no send call.

```bash
python3 -m pytest -q
```

To exercise the service against your account, export the key and provide a real creator address:

```bash
export INFRAI_API_KEY="your-key"
python3 scripts/cutover.py --asset-id asset-42 --creator-email creator@example.com --event published
```

## The working path

`handle_asset_event` is the migration boundary. A hard bounce calls `email.suppression.add`; a later published event calls `email.suppression.check` before `email.send`. The email body uses the documented `to`, `subject`, and `body` fields, and the response envelope is decoded before its result is used. The send request carries an asset-shaped idempotency key, so the same cutover command has a stable request identity.

The HTTP client sets an explicit method, sends `Authorization: Bearer` from the environment, returns API errors to the service, and backs off on rate limiting. It is deliberately small enough to replace the incumbent SES/SendGrid adapter one route at a time.

## Cutover checklist and rollback

1. Run the pytest decision test and inspect the printed result for a staging creator.
2. Mirror the incumbent event consumer into `scripts/cutover.py` while keeping the moderation queue as the source of truth.
3. Send a small live-event sample, then compare suppression decisions and `message_id` records.
4. Switch the notification consumer after the sample is clean.

Rollback is a configuration-level change: point the event consumer back to the incumbent adapter, leave the moderation queue untouched, and keep the suppression entries. Re-run the focused test before resuming the migration.

## Layout

`src/bounce_service.py` owns the business decision. `src/infrai_client.py` contains the request boundary. `scripts/cutover.py` is the runnable route-shaped entry point, and `tests/test_bounce_service.py` checks the two observable decisions.

MIT

## Wiring it up for real: Game Creator Bounce Cutover

The code stays simple on purpose — here's what to set up before going live: The details below apply to Game Creator Bounce Cutover.

**Account & key**

**Game Creator Bounce Cutover:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Game Creator Bounce Cutover: Email deliverability (required for real sending)**
- **Game Creator Bounce Cutover:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Game Creator Bounce Cutover:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Game Creator Bounce Cutover:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
