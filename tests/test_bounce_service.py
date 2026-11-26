from src.bounce_service import AssetEvent, handle_asset_event


class FakeClient:
    def __init__(self, suppressed=False):
        self.suppressed = suppressed
        self.calls = []

    def suppression_add(self, email, reason):
        self.calls.append(("add", email, reason))

    def suppression_check(self, email):
        self.calls.append(("check", email))
        return {"ok": True, "data": {"suppressed": self.suppressed}}

    def send_email(self, to, subject, body, request_id):
        self.calls.append(("send", to, request_id))
        return {"ok": True, "data": {"message_id": "message-1"}}


def test_hard_bounce_enters_moderation_without_a_notification():
    client = FakeClient()
    event = AssetEvent("asset-7", "creator@example.com", "hard_bounce", "appeals")

    result = handle_asset_event(event, client, "asset-7")

    assert result.action == "queued_for_moderation"
    assert client.calls == [("add", "creator@example.com", "hard_bounce")]


def test_clear_creator_receives_one_notification():
    client = FakeClient()
    event = AssetEvent("asset-8", "creator@example.com", "published", "creator-review")

    result = handle_asset_event(event, client, "asset-8")

    assert result.action == "notified"
    assert client.calls == [("check", "creator@example.com"), ("send", "creator@example.com", "asset-8")]
