# Order Support Assistant

Connect-style event -> Lambda -> DynamoDB (own order only) + S3 (policy) -> Bedrock -> reply or handoff.

## Run locally (no AWS account)
    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements-dev.txt
    python local/run_demo.py
    pytest -q

## Design choices
- Ownership is in the DynamoDB key, so "not found" and "not yours" look identical.
- Refund or agent requests are caught by rules before any AWS call.
- Dates are calculated in code; the model only words the answer.
- Any AWS error, truncated output or unsure answer goes to a human.

## Limits
- Bedrock is stubbed: tests prove the routing, not the quality of model answers.
- Keyword rules are blunt ("what is your refund policy?" also hands off).
- English only, one order per question.

## Deploy (optional, costs money)
Needs Node, the CDK CLI, AWS credentials and access to the model in your region.

    cdk bootstrap && cdk deploy
    python local/seed.py <TableName output>

Change the model with `cdk deploy -c model_id=...` (inference profiles also need an IAM change).
Connect the Lambda to a contact flow that sets `customer_id` only after verifying the caller.

## Free local model (optional)
Install Ollama from https://ollama.com, then:

    ollama pull llama3.2:3b
    python local/ollama_demo.py

This checks the flow with a real model. It does not show how Bedrock would answer.
