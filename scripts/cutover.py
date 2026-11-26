"""Run one creator-asset notification through the migration boundary."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.bounce_service import AssetEvent, handle_asset_event
from src.infrai_client import InfraiClient


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--asset-id", required=True)
    parser.add_argument("--creator-email", required=True)
    parser.add_argument("--event", choices=("published", "hard_bounce"), default="published")
    parser.add_argument("--queue", default="creator-review")
    args = parser.parse_args()
    result = handle_asset_event(
        AssetEvent(args.asset_id, args.creator_email, args.event, args.queue),
        InfraiClient(),
        request_id=f"asset-{args.asset_id}",
    )
    print(f"{result.asset_id}: {result.action} ({result.reason})")


if __name__ == "__main__":
    main()
