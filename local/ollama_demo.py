"""Run the full flow with a free local model: python local/ollama_demo.py"""
import json
import os
import sys
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from botocore.exceptions import EndpointConnectionError
from moto import mock_aws

import fixtures
import handler

URL = "http://localhost:11434/api/chat"
MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")


class OllamaClient:
    """Looks like the Bedrock client's converse() but calls Ollama."""

    def converse(self, system, messages, inferenceConfig, **_):
        body = {"model": MODEL, "stream": False,
                "messages": [{"role": "system", "content": system[0]["text"]},
                             {"role": "user", "content": messages[0]["content"][0]["text"]}],
                "options": {"temperature": inferenceConfig["temperature"],
                            "num_predict": inferenceConfig["maxTokens"]}}
        request = urllib.request.Request(URL, json.dumps(body).encode(),
                                         {"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.load(response)
        except OSError as error:  # Ollama not running, model missing, timeout
            raise EndpointConnectionError(endpoint_url=URL) from error
        print("RAW:", repr(data["message"]["content"]), data.get("done_reason"))
        stop = "end_turn" if data.get("done_reason") == "stop" else "max_tokens"
        return {"stopReason": stop,
                "output": {"message": {"content": [{"text": data["message"]["content"]}]}}}


def main():
    fixtures.set_env()
    with mock_aws():
        fixtures.create_resources()
        aws_client = handler.client
        handler.client = lambda name: OllamaClient() if name == "bedrock-runtime" else aws_client(name)
        for question in ["Where is ORD-101?", "Can I return ORD-101?",
                         "Do you ship ORD-101 to Mars?", "Where is ORD-202?", "I want a refund"]:
            result = handler.lambda_handler(fixtures.event(question), today=date.today())
            print(f"\n{question}\n{json.dumps(result, indent=2)}")


if __name__ == "__main__":
    main()
