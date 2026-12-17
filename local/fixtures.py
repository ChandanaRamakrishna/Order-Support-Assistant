import os
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parents[1]
ORDERS = [
    {"customer_id": "C1", "order_id": "ORD-101", "item": "Headphones", "status": "DELIVERED",
     "delivered_on": "2026-12-07"},
    {"customer_id": "C2", "order_id": "ORD-202", "item": "Kettle", "status": "SHIPPED",
     "eta": "2026-12-21"},
]


def set_env():
    os.environ.update(AWS_ACCESS_KEY_ID="test", AWS_SECRET_ACCESS_KEY="test",
                      AWS_SESSION_TOKEN="test", AWS_DEFAULT_REGION="us-east-1",
                      TABLE_NAME="orders", BUCKET_NAME="policies",
                      MODEL_ID="amazon.nova-lite-v1:0")


def put_orders(table_name):
    db = boto3.client("dynamodb")
    for order in ORDERS:
        db.put_item(TableName=table_name, Item={k: {"S": v} for k, v in order.items()})


def create_resources():
    """Call inside moto's mock_aws()."""
    boto3.client("dynamodb").create_table(
        TableName="orders", BillingMode="PAY_PER_REQUEST",
        KeySchema=[{"AttributeName": "customer_id", "KeyType": "HASH"},
                   {"AttributeName": "order_id", "KeyType": "RANGE"}],
        AttributeDefinitions=[{"AttributeName": n, "AttributeType": "S"}
                              for n in ("customer_id", "order_id")])
    put_orders("orders")
    s3 = boto3.client("s3")
    s3.create_bucket(Bucket="policies")
    s3.put_object(Bucket="policies", Key="policy.md", Body=(ROOT / "data/policy.md").read_bytes())


def event(question, customer_id="C1", **attributes):
    return {"Details": {"ContactData": {"Attributes": {"customer_id": customer_id, **attributes}},
                        "Parameters": {"question": question}}}


def model_reply(text, stop="end_turn"):
    return {"output": {"message": {"role": "assistant", "content": [{"text": text}]}},
            "stopReason": stop,
            "usage": {"inputTokens": 1, "outputTokens": 1, "totalTokens": 2},
            "metrics": {"latencyMs": 1}}
