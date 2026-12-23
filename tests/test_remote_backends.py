"""Adapter tests. No Codex process or network connections are allowed."""
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, MagicMock

from benchcore import api, codex

def cli_json(*items):
    events = [{"type":"thread.started","thread_id":"SYNTHETIC_SESSION_ID"}]
    events += [{"type":"item.completed","item":item} for item in items]
    events += [{"type":"turn.completed","usage":{"input_tokens":10,"output_tokens":1}}]
    return "\n".join(map(json.dumps,events))

def api_response(content="A", reason="stop", **extra):
    return {"model":"mock-model", "choices":[{"finish_reason":reason,
            "message":{"role":"assistant","content":content,**extra}}]}

class PatchedTest(unittest.TestCase):
    def enter_patch(self, mock):
        value = mock.start()
        self.addCleanup(mock.stop)
        return value

class CodexMockTests(PatchedTest):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        binary = Path(folder.name)/"codex-synthetic"
        binary.write_text("not executable by the test")
        binary.chmod(0o700)
        self.cfg = {"model":"mock-model","codex_path":str(binary)}
        self.run = self.enter_patch(patch("benchcore.codex.subprocess.run"))

    def test_probe_never_invokes_codex(self):
        self.assertEqual(codex.probe(self.cfg)["status"],"ok")
        self.run.assert_not_called()

    def test_codex_stateless_preserves_flags(self):
        self.run.return_value = MagicMock(stdout=cli_json({"type":"agent_message","text":"B"}),stderr="",returncode=0)
        result = codex.generate("-hostile-looking literal prompt",self.cfg)
        self.assertEqual(result["status"],"ok")
        self.assertEqual(result["raw"],"B")
        args,kw = self.run.call_args
        self.assertEqual(args[0][-2:],["--","-hostile-looking literal prompt"])
        self.assertEqual(args[0][1:1+len(codex.FLAGS)], ["mock-model" if x=="MODEL" else x for x in codex.FLAGS])
        self.assertEqual(kw["cwd"],args[0][-3])
        self.assertNotIn("SYNTHETIC_SESSION_ID",json.dumps(result))
        self.run.assert_called_once()

    def test_rejects_unavailable_sampling_controls(self):
        self.assertEqual(codex.generate("sim",self.cfg,6)["error_class"],"sampling_control_not_available")
        self.assertEqual(codex.generate("sim",{**self.cfg,"temperature":0})["status"],"unsupported")
        self.run.assert_not_called()

    def test_no_tool_and_no_hidden_error_answer(self):
        reply = {"type":"agent_message","text":"B"}
        for item, cls in (
            ({"type":"command_execution"},"unexpected_tool_or_event"),
            ({"type":"error","message":"synthetic"},"codex_error_event"),
        ):
            self.run.return_value = MagicMock(stdout=cli_json(reply,item),stderr="",returncode=0)
            r=codex.generate("sim",self.cfg)
            self.assertEqual(r["error_class"], cls)
            self.assertIsNone(r["raw"])

    def test_transport_quota_no_raw_diagnostic(self):
        self.run.return_value = MagicMock(stdout="not json",stderr="usage limit SECRET",returncode=1)
        result=codex.generate("sim",self.cfg)
        self.assertEqual(result["status"],"quota")
        self.assertNotIn("SECRET",json.dumps(result))

class ApiMockTests(PatchedTest):
    def setUp(self):
        self.cfg={"model":"mock-model","base_url":"https://example.test/v1","api_key_env":"BENCH_TOKEN"}
        self.enter_patch(patch.dict(os.environ, {"BENCH_TOKEN":"synthetic-local-test-token"}))
        self.connect=self.enter_patch(patch("benchcore.api.http.client.HTTPSConnection"))
        self.sock=self.connect.return_value

    def serve(self,status,data):
        payload=json.dumps(data).encode()
        response=MagicMock(status=status)
        response.read.side_effect=io.BytesIO(payload).read
        self.sock.getresponse.return_value=response
        return response

    def test_probe_does_not_connect(self):
        self.assertEqual(api.probe(self.cfg)["status"],"ok")
        self.connect.assert_not_called()

    def test_canonical_stateless_payload_no_redirect(self):
        self.serve(200,api_response())
        result=api.generate("sim",self.cfg)
        self.assertEqual(result["raw"],"A")
        args,kw=self.sock.request.call_args
        self.assertEqual(args,("POST","/v1/chat/completions"))
        self.assertEqual(kw["headers"]["Authorization"],"Bearer synthetic-local-test-token")
        self.assertEqual(json.loads(kw["body"]),{"model":"mock-model","messages":[{"role":"user","content":"sim"}],"stream":False,"n":1})
        self.assertNotIn("synthetic-local-test-token",json.dumps(result))
        self.serve(302,{"location":"https://other.invalid"})
        result=api.generate("sim",self.cfg)
        self.assertEqual(result["error_class"],"redirect_rejected")
        self.assertEqual(self.connect.call_count,2)
        self.sock.getresponse.return_value.read.assert_not_called()

    def test_rejects_untrusted_endpoint_shapes_without_connection(self):
        for endpoint in ("http://example.test/v1","https://user@example.test/v1","https://example.test/v1?k=secret",
                         "https://example.test/a/../v1","https://example.test/v1#fragment","https://example.test/v1%2Fchat"):
            self.assertEqual(api.generate("sy",{**self.cfg,"base_url":endpoint})["status"],"unsupported")
        self.connect.assert_not_called()

    def test_opt_in_and_explicit_modern_output_limit(self):
        self.assertEqual(api.generate("sim",self.cfg,4)["error_class"],"undeclared_seed")
        self.assertEqual(api.generate("sim",{**self.cfg,"temperature":1})["error_class"],"undeclared_temperature")
        self.connect.assert_not_called()
        self.serve(200,api_response())
        config={**self.cfg,"temperature":1,"supported_options":["seed","temperature"],"max_tokens":123}
        result=api.generate("sim",config,4)
        body=json.loads(self.sock.request.call_args.kwargs["body"])
        self.assertEqual((body["temperature"],body["seed"],body["max_completion_tokens"]),(1,4,123))
        self.assertFalse(result["metadata"]["sampling_controls_confirmed"])

    def test_refusal_truncation_tools_do_not_return_raw(self):
        for reason, kwargs, expected in (
            ("stop", {"refusal":"No"}, "refusal_or_filter"),
            ("length", {}, "completion_truncated"),
            ("tool_calls", {"tool_calls":[{"x":1}]}, "unexpected_tool_response"),
            ("content_filter", {}, "refusal_or_filter"),
            ("vendor_new_reason", {}, "unsupported_finish_reason")
        ):
            self.serve(200,api_response("B",reason,**kwargs))
            result = api.generate("sim",self.cfg)
            self.assertEqual(result["error_class"],expected)
            self.assertIsNone(result["raw"])

    def test_rate_auth_quota_without_retry_or_body_leak(self):
        for status, err, expected in ((429,"rate_limit_exceeded","rate_limit"),(429,"insufficient_quota","insufficient_quota"),(401,"invalid_api_key","http_auth"),(400,"unsupported_parameter","model_endpoint_or_option_rejected")):
            before=self.sock.request.call_count
            self.serve(status,{"error":{"code":err,"message":"DO_NOT_LOG"}})
            result=api.generate("sim",self.cfg)
            self.assertEqual(result["error_class"],expected)
            self.assertNotIn("DO_NOT_LOG",json.dumps(result))
            self.assertEqual(self.sock.request.call_count,before+1)

    def test_credential_echo_and_optional_strict_model_identity(self):
        self.serve(200,api_response(content="synthetic-local-test-token"))
        self.assertEqual(api.generate("sim",self.cfg)["error_class"],"credential_in_response")
        self.serve(200,{**api_response(),"model":"alias-2026-01-01"})
        self.assertEqual(api.generate("sim",{**self.cfg,"require_model_match":True})["status"],"reroute")
        self.serve(200,{**api_response(),"model":"alias-2026-01-01"})
        self.assertFalse(api.generate("sim",self.cfg)["metadata"]["reported_model_id_matches_request"])

