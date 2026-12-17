import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from botocore.stub import Stubber
from moto import mock_aws

import fixtures
import handler

SCENARIOS = [  # (title, question, stubbed Bedrock result)
    ("Status", "Where is ORD-101?", "ORD-101 (Headphones) was delivered on 7 December."),
    ("Return", "Can I return ORD-101?", "Yes, if unused and in original packaging, within 30 days of delivery."),
    ("Other customer's order", "Where is ORD-202?", None),
    ("Refund", "I want a refund", None),
    ("Throttled", "Where is ORD-101?", "THROTTLE"),
]


def main():
    fixtures.set_env()
    with mock_aws():
        fixtures.create_resources()
        for title, question, stub in SCENARIOS:
            handler.client.cache_clear()
            with Stubber(handler.client("bedrock-runtime")) as bedrock:
                if stub == "THROTTLE":
                    bedrock.add_client_error("converse", "ThrottlingException", http_status_code=429)
                elif stub:
                    bedrock.add_response("converse", fixtures.model_reply(stub))
                result = handler.lambda_handler(fixtures.event(question), today=date(2026, 12, 17))
            print(f"\n{title}: {question}\n{json.dumps(result, indent=2)}")


if __name__ == "__main__":
    main()
