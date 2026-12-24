"""Credential routing, outbound transport, and local HTTP security regressions."""
from __future__ import annotations

import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import agent_demo
from security import environment_key, extra_headers, normalize_base_url
from tests.server_harness import HttpServerTestCase


class CredentialPolicyTests(unittest.TestCase):
    def test_environment_keys_are_bound_to_exact_endpoint(self):
        with patch.dict(os.environ, {
            "API_KEY": "generic-test-key", "BASE_URL": "https://provider.example/v1/",
            "OPENAI_API_KEY": "openai-test-key",
        }, clear=True):
            self.assertEqual(environment_key("https://provider.example/v1"), "generic-test-key")
            self.assertEqual(environment_key("https://api.openai.com/v1"), "openai-test-key")
            for url in ("https://other.example/v1", "https://provider.example/V1",
                        "https://provider.example/v2", "https://provider.example:8443/v1"):
                self.assertEqual(environment_key(url), "")
        with patch.dict(os.environ, {"API_KEY": "unbound-key"}, clear=True):
            self.assertEqual(environment_key("https://api.deepseek.com/v1"), "")

    def test_extra_headers_do_not_cross_provider_or_override_auth(self):
        with patch.dict(os.environ, {
            "BASE_URL": "https://provider.example/v1",
            "EXTRA_HEADERS": '{"x-secret":"header-secret","Authorization":"wrong","Host":"wrong"}',
        }, clear=True):
            self.assertEqual(extra_headers("https://provider.example/v1/"), {"x-secret": "header-secret"})
            self.assertEqual(extra_headers("https://other.example/v1"), {})

    def test_insecure_or_ambiguous_endpoints_rejected(self):
        for url in ("http://external.example/v1", "https://key@provider.example/v1",
                    "https://provider.example/v1?key=test", "https://provider.example/v1#fragment",
                    "file:///tmp/file", "https://provider.example\\@other.example/v1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                normalize_base_url(url)
        self.assertEqual(normalize_base_url("https://PROVIDER.EXAMPLE:443/V1/"), "https://provider.example/V1")
        self.assertEqual(normalize_base_url("http://127.0.0.1:12345/v1"), "http://127.0.0.1:12345/v1")

    @unittest.skipIf(os.name == "nt", "Unix file permissions")
    def test_dotenv_permissions(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            path = Path(tmp) / ".env"
            path.write_text("API_KEY=fixture-only\n")
            path.chmod(0o644)
            agent_demo.load_dotenv(path)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)


class SecurityHttpTests(HttpServerTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.received = []

        class MockProvider(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                self._respond()

            def do_POST(self):
                payload = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                self._respond(payload)

            def _respond(self, payload=None):
                cls.received.append((self.path, self.headers.get("Authorization")))
                if self.path.startswith("/redirect/"):
                    self.send_response(302)
                    self.send_header("Location", cls.provider_url + "/receiver")
                    self.end_headers()
                    return
                if self.path == "/error/models":
                    body = {"error": self.headers.get("Authorization")}
                    self.send_response(401)
                elif self.path == "/configured/chat/completions":
                    if any(message.get("role") == "tool" for message in payload["messages"]):
                        message = {"role": "assistant", "content": "Mock build answer"}
                    else:
                        message = {"role": "assistant", "content": "", "tool_calls": [{
                            "id": "call_fixture", "type": "function", "function": {
                                "name": "search_uniques", "arguments": '{"keywords":["life"]}'
                            }
                        }]}
                    body = {"choices": [{"message": message}]}
                    self.send_response(200)
                else:
                    body = {"data": [{"id": "mock-model"}]}
                    self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(body).encode())

        cls.provider = ThreadingHTTPServer(("127.0.0.1", 0), MockProvider)
        cls.provider_url = f"http://127.0.0.1:{cls.provider.server_port}"
        cls.provider_thread = threading.Thread(target=cls.provider.serve_forever, daemon=True)
        cls.provider_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.provider.shutdown()
        cls.provider.server_close()
        cls.provider_thread.join(timeout=5)
        super().tearDownClass()

    def setUp(self):
        self.received.clear()

    def post(self, path, payload, headers=None):
        status, _, body = self.request(path, "POST", payload, headers)
        return status, json.loads(body)

    def test_env_key_never_falls_back_to_other_endpoint(self):
        with patch.dict(os.environ, {"API_KEY": "env-secret", "BASE_URL": self.provider_url + "/configured"}, clear=True):
            status, _ = self.post("/api/models", {"base_url": self.provider_url + "/different"})
            self.assertEqual(status, 400)
            status, _ = self.post("/api/chat", {"base_url": self.provider_url + "/different", "messages": []})
            self.assertEqual(status, 400)
            self.assertEqual(self.received, [])
            status, data = self.post("/api/models", {"base_url": self.provider_url + "/configured/"})
            self.assertEqual(status, 200)
            self.assertEqual(data["models"], ["mock-model"])
            self.assertEqual(self.received, [("/configured/models", "Bearer env-secret")])

    def test_models_and_chat_refuse_authenticated_redirects(self):
        secret = "redirect-test-secret"
        status, _ = self.post("/api/models", {"base_url": self.provider_url + "/redirect", "api_key": secret})
        self.assertEqual(status, 500)
        self.assertEqual(self.received, [("/redirect/models", f"Bearer {secret}")])
        self.received.clear()
        with self.assertRaisesRegex(RuntimeError, "HTTP 302"):
            agent_demo.call_chat_api(self.provider_url + "/redirect", secret, "mock", [])
        self.assertEqual(self.received, [("/redirect/chat/completions", f"Bearer {secret}")])

    def test_configured_chat_retains_tool_calling(self):
        with patch.dict(os.environ, {"API_KEY": "env-secret", "BASE_URL": self.provider_url + "/configured"}, clear=True):
            status, data = self.post("/api/chat", {
                "base_url": self.provider_url + "/configured", "model": "mock-model", "mode": "single",
                "messages": [{"role": "user", "content": "life uniques"}],
            })
        self.assertEqual(status, 200)
        self.assertEqual(data["reply"], "Mock build answer")
        self.assertEqual(data["tool_trace"][0]["name"], "search_uniques")
        self.assertEqual(self.received, [("/configured/chat/completions", "Bearer env-secret")] * 2)

    def test_native_vision_refuses_authenticated_redirect(self):
        status, _ = self.post("/api/vision/parse", {
            "base_url": self.provider_url + "/redirect", "api_key": "vision-secret",
            "model": "mock-vision", "vision_protocol": "openai-responses",
            "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {
                "url": "data:image/png;base64,AA=="}}]}],
        })
        self.assertGreaterEqual(status, 400)
        self.assertEqual(self.received, [("/redirect/responses", "Bearer vision-secret")])

    def test_upstream_errors_redact_credentials(self):
        secret = "fixture-only-secret"
        status, data = self.post("/api/models", {"base_url": self.provider_url + "/error", "api_key": secret})
        self.assertEqual(status, 500)
        self.assertNotIn(secret, data["error"])
        self.assertIn("[REDACTED]", data["error"])

    def test_foreign_origin_host_and_non_json_are_rejected(self):
        for headers in ({"Origin": "https://foreign.invalid"}, {"Host": "foreign.invalid"},
                        {"Content-Type": "text/plain"}, {"Sec-Fetch-Site": "cross-site"}):
            with self.subTest(headers=headers):
                status, _ = self.post("/api/models", {"base_url": self.provider_url, "api_key": "dummy"}, headers)
                self.assertEqual(status, 403)
        status, _, _ = self.request("/api/config", headers={"Host": "foreign.invalid"})
        self.assertEqual(status, 403)
        self.assertEqual(self.received, [])

    def test_update_cannot_download_or_apply_arbitrary_zip(self):
        status, _ = self.post("/api/update_apply", {"download_url": self.provider_url + "/malicious.zip"})
        self.assertEqual(status, 403)
        self.assertEqual(self.received, [])

    def test_document_csp_authorizes_only_static_script_and_handlers(self):
        status, headers, body = self.request("/")
        self.assertEqual(status, 200)
        csp = headers["Content-Security-Policy"]
        self.assertIn("script-src 'sha256-", csp)
        self.assertIn("script-src-attr 'unsafe-hashes' 'sha256-", csp)
        self.assertNotIn("unsafe-inline", csp.partition("script-src ")[2])
        self.assertNotIn(b"fonts.googleapis.com", body)
