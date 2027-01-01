"""Runs the real command against a local stand-in for each provider's API."""

import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
PLAN = {
    "topic": "Microservice",
    "summary": "Small services that work together.",
    "prerequisites": ["HTTP basics"],
    "modules": [
        {
            "title": "Why split an application?",
            "objective": "Explain when microservices help",
            "key_concepts": ["monolith", "service boundary"],
            "exercise": "Draw the services of an online shop",
            "estimated_hours": 2,
        }
    ],
}


PROVIDERS = {
    "gemini": {
        "TUTOR_MODEL": "",  # The default model
        "GOOGLE_API_KEY": "test",
    },
    "claude": {
        "TUTOR_MODEL": "anthropic:claude-opus-5-6",
        "ANTHROPIC_API_KEY": "test",
    },
}


def gemini_reply(text, truncated):
    return {
        "candidates": [
            {
                "content": {"role": "model", "parts": [{"text": text}]},
                "finishReason": "MAX_TOKENS" if truncated else "STOP",
                "index": 0,
            }
        ],
        "usageMetadata": {"promptTokenCount": 1, "candidatesTokenCount": 1, "totalTokenCount": 2},
    }


def claude_reply(text, truncated):
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-6",
        "content": [{"type": "text", "text": text}],
        "stop_reason": "max_tokens" if truncated else "end_turn",
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


@pytest.fixture
def api():
    state = {"requests": [], "reply": json.dumps(PLAN), "truncated": False, "status": 200, "delay": 0}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            state["requests"].append((self.path, json.loads(body)))
            make_reply = gemini_reply if "gemini" in self.path else claude_reply
            data = json.dumps(make_reply(state["reply"], state["truncated"])).encode()
            time.sleep(state["delay"])
            self.send_response(state["status"])
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.handle_error = lambda *args: None  # The client hangs up in the timeout test
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state["url"] = f"http://127.0.0.1:{server.server_port}"
    yield state
    server.shutdown()
    server.server_close()


def run(topic, api, provider, *options, **extra_env):
    env = os.environ | PROVIDERS[provider] | {
        "ANTHROPIC_API_URL": api["url"],
        "GOOGLE_GEMINI_BASE_URL": api["url"],
        "NO_PROXY": "127.0.0.1",
        "no_proxy": "127.0.0.1",
    } | extra_env
    return subprocess.run(
        [sys.executable, "-m", "tutor", topic, *options], cwd=ROOT, env=env, capture_output=True, text=True
    )


@pytest.mark.parametrize("provider", PROVIDERS)
def test_prints_plan_as_json(api, provider):
    result = run("Microservice", api, provider)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == PLAN
    assert "Asking " in result.stderr
    assert "Got the plan" in result.stderr

    path, request = api["requests"][0]
    sent = json.dumps(request)
    assert "Topic: Microservice" in sent
    assert "Create a learning plan" in sent
    assert "estimated_hours" in sent  # The JSON schema is sent along
    if provider == "gemini":
        assert "gemini-4-hydrogen" in path
    else:
        assert request["model"] == "claude-opus-5-6"


def test_empty_topic_fails_without_calling_the_model(api):
    result = run("  ", api, "gemini")
    assert result.returncode == 1
    assert "Topic must not be empty" in result.stderr
    assert api["requests"] == []


@pytest.mark.parametrize("provider", PROVIDERS)
@pytest.mark.parametrize(
    ("reply", "truncated"), [('{"topic": "Microservice"}', False), ('{"topic": "Micro', True)]
)
def test_incomplete_reply_is_an_error_and_prints_no_json(api, provider, reply, truncated):
    api.update(reply=reply, truncated=truncated)
    result = run("Microservice", api, provider)
    assert result.returncode == 1
    assert result.stdout == ""
    assert "Could not create a plan" in result.stderr


@pytest.mark.parametrize("provider", PROVIDERS)
@pytest.mark.parametrize(
    ("status", "advice"),
    [(404, "model name does not exist"), (429, "usage limit"), (503, "provider has a problem")],
)
def test_api_failure_shows_requests_and_advice(api, provider, status, advice):
    api["status"] = status
    result = run("Microservice", api, provider)
    assert result.returncode == 1
    assert result.stdout == ""
    assert f"{status}" in result.stderr
    assert advice in result.stderr


@pytest.mark.parametrize("provider", PROVIDERS)
def test_slow_model_times_out(api, provider):
    api["delay"] = 3
    result = run("Microservice", api, provider, TUTOR_TIMEOUT="0.5")
    assert result.returncode == 1
    assert "The model was too slow" in result.stderr


def test_model_option_overrides_the_setting(api):
    result = run("Microservice", api, "gemini", "--model", "google_genai:gemini-3.8-flash")
    assert result.returncode == 0, result.stderr
    assert "gemini-3.8-flash" in api["requests"][0][0]
