from unittest import TestCase
from unittest.mock import patch
from benchcore import ollama

D = "3a" * 32
CFG = {"model": "qwen3:4b", "base_url": "http://127.0.0.1:11434"}
TAG = {"name":"qwen3:4b", "model":"qwen3:4b", "size":8,
       "digest":D, "details":{"format":"gguf", "quantization_level":"Q4_K_M"}}
SHOW = {"details":{"format":"gguf","quantization_level":"Q4_K_M","family":"qwen3"},
        "capabilities":["completion","thinking"], "thinking":{"values":[False,True]},
        "template":"{{ .Prompt }}", "system":"do not persist this test string"}
GEN = {"model":"qwen3:4b","response":" A","done":True,"done_reason":"stop",
       "thinking":"don't retain this","eval_count":2,
       "logprobs":[{"token":" A","logprob":-0.1,"bytes":[32,65],
                    "top_logprobs":[{"token":" B","logprob":-2.6,"bytes":[32,66]}]}]}


class OllamaTests(TestCase):
    def setUp(self):
        ollama._CACHE.clear()

    def test_denies_nonlocal_origins_before_request(self):
        for url in [
            "https://127.0.0.1:11434","http://192.168.1.1","http://localhost.evil",
            "http://localhost:0", "http://127.0.0.1@evil", "http://127.1:11434",
            "http://127.0.0.1/api", "http://localhost/?x=y", "http://[::ffff:127.0.0.1]:11434",
            "ftp://localhost:11434", "http://localhost#fragment"]:
            with self.subTest(url=url), patch.object(ollama,"_request") as req:
                self.assertEqual(ollama.probe({**CFG,"base_url":url})["status"],"error")
                req.assert_not_called()
        self.assertEqual(ollama._endpoint("http://LOCALHOST:14000"),("127.0.0.1",14000))
        self.assertEqual(ollama._endpoint("http://[::1]:11434"),("::1",11434))

    def test_refuses_cloud_suffix_inventory_and_show(self):
        with patch.object(ollama,"_request") as req:
            self.assertEqual(ollama.probe({**CFG,"model":"qwen3:4b-cloud"})["error_class"],"remote_model_refused")
            req.assert_not_called()
        with patch.object(ollama,"_request",side_effect=[{"version":"0.24.0"},{"models":[{**TAG,"remote_model":"remote"}]}]):
            self.assertEqual(ollama.probe(CFG)["error_class"],"remote_model_refused")
        with patch.object(ollama,"_request",side_effect=[{"version":"0.24.0"},{"models":[TAG]},{**SHOW,"remote_host":"https://upstream"}]):
            self.assertEqual(ollama.probe(CFG)["error_class"],"remote_model_refused")

    def test_redirect_is_never_followed(self):
        with patch.object(ollama.http.client,"HTTPConnection") as factory:
            conn = factory.return_value
            conn.getresponse.return_value.status = 302
            result = ollama.probe(CFG)
            self.assertEqual(result["error_class"],"redirect_refused")
            self.assertEqual(conn.request.call_count,1)
            conn.close.assert_called_once()

    def test_probe_identifies_model_and_does_not_generate(self):
        with patch.object(ollama,"_request",side_effect=[{"version":"0.24.0"},{"models":[TAG]},SHOW]) as req:
            result = ollama.probe(CFG)
            self.assertEqual([x.args[2] for x in req.call_args_list], ["/api/version","/api/tags","/api/show"])
        self.assertEqual(result["metadata"]["model_digest"],D)
        self.assertEqual(result["metadata"]["quantization"],"Q4_K_M")
        self.assertEqual(result["metadata"]["model_format"],"gguf")
        self.assertEqual(result["metadata"]["runtime_version"],"0.24.0")
        self.assertNotIn("do not persist",str(result))

    def test_unknown_unpinned_model_and_invalid_config_never_generate(self):
        with patch.object(ollama,"_request",side_effect=[{"version":"0.24.0"},{"models":[TAG]}]) as req:
            self.assertEqual(ollama.generate("Prompt",{**CFG,"expected_digest":"9b"*32},7)["error_class"],"model_digest_mismatch")
            self.assertEqual(req.call_count,2)
        with patch.object(ollama,"_request") as req:
            self.assertEqual(ollama.generate("Prompt",{**CFG,"max_tokens":3,"num_predict":5},2)["error_class"],"invalid_config")
            self.assertEqual(ollama.generate("Prompt",CFG,True)["error_class"],"invalid_config")
            req.assert_not_called()

    def test_generate_explicit_options_logprobs_and_discard_thinking(self):
        with patch.object(ollama,"_request",side_effect=[{"version":"0.24.0"},{"models":[TAG]},SHOW,GEN]) as req:
            config={**CFG,"logprobs":True,"top_logprobs":10,"max_tokens":32,"temperature":0.0}
            result = ollama.generate("Prompt",config,0)
            sent=req.call_args.args[3]
            self.assertEqual(req.call_args.args[2],"/api/generate")
        self.assertEqual(sent["options"],dict(seed=0,num_predict=32,temperature=0.0,top_k=0,top_p=1.0,
                      min_p=0.0,repeat_penalty=1.0,repeat_last_n=0,presence_penalty=0.0,frequency_penalty=0.0))
        self.assertFalse(sent["stream"])
        self.assertFalse(sent["raw"])
        self.assertFalse(sent["think"])
        self.assertEqual(result["status"],"ok")
        self.assertEqual(result["raw"]," A")
        md=result["metadata"]
        self.assertEqual(md["seed_control"],"sent_to_runtime_not_verified")
        self.assertTrue(md["reported_thinking"])
        self.assertEqual(md["logprobs"][0]["top_logprobs"][0]["bytes"],[32,66])
        self.assertEqual(md["logprobs_stage"],"unknown_pre_vs_post_sampling_filters")
        self.assertNotIn("don't retain",str(result))

    def test_truncation_and_reasoning_are_not_valid_outcomes(self):
        for response,kind in [
            ({**GEN,"done_reason":"length"},"truncated"),
            ({**GEN,"done":False},"incomplete_response"),
            ({**GEN,"response":""},"no_answer_thinking_only"),
            ({**GEN,"done_reason":None},"unknown_stop_reason"),
            ({**GEN,"model":"other"},"unexpected_response_model"),
            ({**GEN,"remote_host":"https://upstream.example"},"remote_model_refused")]:
            with self.subTest(kind=kind), patch.object(ollama,"_request",side_effect=[{"version":"0.24.0"},{"models":[TAG]},SHOW,response]):
                ollama._CACHE.clear()
                result=ollama.generate("Prompt",CFG,None)
                self.assertEqual(result["error_class"],kind)
                self.assertIsNone(result["raw"])

    def test_thinking_supported_values_and_logprobs_missing(self):
        with patch.object(ollama,"_request",side_effect=[
                {"version":"0.24.0"},{"models":[TAG]},SHOW, {k:v for k,v in GEN.items() if k != "logprobs"}]) as req:
            bad = ollama.generate("Prompt",{**CFG,"think":"low"},None)
            self.assertEqual(bad["error_class"],"unsupported_thinking_setting")
            good = ollama.generate("Prompt",{**CFG,"logprobs":True},None)
            self.assertFalse(good["metadata"]["logprobs_available"])
            self.assertEqual(good["status"],"ok")
            self.assertEqual(req.call_count,4)

    def test_opt_in_one_token_horizon_never_accepts_truncation_elsewhere(self):
        cap = {**GEN,"thinking":"","done_reason":"length","eval_count":1}
        for overrides, response, allowed in [
            ({"num_predict":1}, cap, False),
            ({"num_predict":1,"one_token_diagnostic":True}, cap, True),
            ({"max_tokens":1,"one_token_diagnostic":True}, cap, True),
            ({"num_predict":1,"one_token_diagnostic":True}, {**cap,"eval_count":2}, False),
            ({"num_predict":1,"one_token_diagnostic":True}, {**cap,"thinking":"x"}, False),
            ({"num_predict":1,"one_token_diagnostic":True}, {**cap,"response":""}, False),
            ({"num_predict":1,"one_token_diagnostic":True}, {**cap,"done_reason":"stop"}, True),
            ({"num_predict":1,"one_token_diagnostic":True}, {**cap,"done_reason":"eos","eval_count":2}, False),
            ({"num_predict":1,"one_token_diagnostic":True}, {**cap,"done_reason":"stop","eval_count":None}, False),
            ({"num_predict":1,"one_token_diagnostic":True}, {**cap,"done_reason":"stop","thinking":"x"}, False),
        ]:
            with self.subTest(overrides=overrides,response=response), patch.object(
                    ollama,"_request",side_effect=[{"version":"0.24.0"},{"models":[TAG]},SHOW,response]):
                ollama._CACHE.clear()
                result=ollama.generate("Prompt",{**CFG,"logprobs":True,**overrides},11)
                self.assertEqual(result["status"],"ok" if allowed else "error")
                self.assertEqual(result["metadata"]["done_reason"],response["done_reason"])
                self.assertEqual(result["metadata"].get("capped_one_token",False),allowed and response["done_reason"]=="length")
                if allowed:
                    self.assertTrue(result["metadata"]["logprobs_available"])
                    self.assertEqual(result["raw"]," A")
                else:
                    self.assertEqual(result["error_class"],"one_token_unverified" if overrides.get("one_token_diagnostic") else "truncated")
                    self.assertIsNone(result["raw"])
        with patch.object(ollama,"_request") as req:
            for opts in ({"num_predict":2},{"num_predict":1,"think":None}):
                self.assertEqual(ollama.generate("Prompt",{**CFG,"one_token_diagnostic":True,**opts},11)["error_class"],"invalid_config")
            req.assert_not_called()

    def test_default_think_false_omitted_from_plain_or_unknown_models(self):
        for model_details in ({**SHOW,"capabilities":["completion"],"thinking":None},
                              {**SHOW,"capabilities":None,"thinking":None}):
            with self.subTest(model_details=model_details), patch.object(ollama,"_request",side_effect=[
                    {"version":"0.24.0"},{"models":[TAG]},model_details,{**GEN,"thinking":""}]) as req:
                ollama._CACHE.clear()
                result=ollama.generate("Prompt",CFG,17)
                sent=req.call_args.args[3]
                self.assertEqual(result["status"],"ok")
                self.assertNotIn("think",sent)
                self.assertFalse(result["metadata"]["thinking_option_sent"])
                self.assertIsNone(result["metadata"]["thinking_value_sent"])
                self.assertEqual(sent["options"]["seed"],17)

    def test_connection_timeout(self):
        with patch.object(ollama.http.client,"HTTPConnection") as factory:
            factory.return_value.request.side_effect=TimeoutError("do not copy raw diagnostic")
            result = ollama.probe(CFG)
        self.assertEqual(result["error_class"],"timeout")
        self.assertNotIn("do not copy",str(result))
