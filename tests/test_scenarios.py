from datetime import date

import pytest
from botocore.stub import Stubber
from moto import mock_aws

import fixtures
import handler

TODAY = date(2026, 12, 17)


@pytest.fixture
def bedrock():
    fixtures.set_env()
    with mock_aws():
        fixtures.create_resources()
        handler.client.cache_clear()
        with Stubber(handler.client("bedrock-runtime")) as stub:
            yield stub
            stub.assert_no_pending_responses()
    handler.client.cache_clear()


def ask(question, **kwargs):
    return handler.lambda_handler(fixtures.event(question, **kwargs), today=TODAY)


@pytest.mark.parametrize("question", ["Where is ORD-101?", "Can I return ORD-101?"])
def test_reply(bedrock, question):
    bedrock.add_response("converse", fixtures.model_reply("Stub answer."))
    assert ask(question) == {"reply": "Stub answer.", "handoff": "false", "reason": ""}


def test_follow_up_uses_session_order(bedrock):
    bedrock.add_response("converse", fixtures.model_reply("Yes."))
    assert ask("Can I return it?", order_id="ORD-101")["handoff"] == "false"


@pytest.mark.parametrize("question,reason", [
    ("Where is ORD-202?", "order_not_available"),  # belongs to C2
    ("Where is ORD-999?", "order_not_available"),
    ("I want a refund", "customer_requested"),
    ("Get me an agent", "customer_requested"),
    ("Where is my stuff?", "order_id_missing"),
])
def test_handoff_without_calling_model(bedrock, question, reason):
    result = ask(question)
    assert result["reason"] == reason
    assert "Kettle" not in result["reply"]


def test_unidentified_customer(bedrock):
    assert ask("Where is ORD-101?", customer_id="")["reason"] == "unidentified_customer"


def test_throttled(bedrock):
    bedrock.add_client_error("converse", "ThrottlingException", http_status_code=429)
    assert ask("Where is ORD-101?")["reason"] == "service_error"


@pytest.mark.parametrize("text,stop", [("HANDOFF", "end_turn"), ("Your order", "max_tokens")])
def test_unusable_model_output(bedrock, text, stop):
    bedrock.add_response("converse", fixtures.model_reply(text, stop))
    assert ask("Where is ORD-101?")["reason"] == "model_unsure"
