"""Domain workflow for creator notifications after a hard bounce."""

from dataclasses import dataclass

from src.infrai_client import InfraiClient


@dataclass(frozen=True)
class AssetEvent:
    asset_id: str
    creator_email: str
    event_kind: str
    moderation_queue: str


@dataclass(frozen=True)
class DeliveryDecision:
    asset_id: str
    action: str
    reason: str


def handle_asset_event(event: AssetEvent, client: InfraiClient, request_id: str) -> DeliveryDecision:
    if event.event_kind == "hard_bounce":
        client.suppression_add(event.creator_email, "hard_bounce")
        return DeliveryDecision(event.asset_id, "queued_for_moderation", event.moderation_queue)

    status = client.suppression_check(event.creator_email)
    suppressed = bool(status.get("data", {}).get("suppressed", False))
    if suppressed:
        return DeliveryDecision(event.asset_id, "held", "creator_email_suppressed")

    client.send_email(
        event.creator_email,
        "Your game asset is ready for review",
        f"Asset {event.asset_id} is waiting in {event.moderation_queue}.",
        request_id,
    )
    return DeliveryDecision(event.asset_id, "notified", "creator_email_clear")
