"""Single-call stateless Chat Completions adapter. probe() never sends requests.

Wire reference: https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create
Compatibility is endpoint/model-specific. A sent seed is best-effort where
supported, not a determinism guarantee; settings are never inferred from names.
Direct HTTPS with certificate validation, no redirect, no implicit proxy.
"""
import http.client
import json
import os
import re
import socket
import ssl
from urllib.parse import urlsplit

BODY_LIMIT = 2 * 1024 * 1024
MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:+@-]{0,191}")
ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,127}")
OPTIONS = {"temperature", "top_p", "seed"}

class ConfigurationError(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code

def _result(status, raw=None, error_class=None, metadata=None):
    return {"status": status, "raw": raw, "error_class": error_class,
            "metadata": metadata or {"backend": "api"}}

def _endpoint(config):
    base = config.get("endpoint") or config.get("base_url")
    if not isinstance(base, str) or not re.fullmatch(r"https://[^\s\x00-\x1f\x7f]+", base):
        raise ConfigurationError("https_endpoint_required")
    try:
        u = urlsplit(base)
        host = u.hostname
        port = u.port
    except ValueError:
        raise ConfigurationError("invalid_endpoint") from None
    if not host or not re.fullmatch(r"[A-Za-z0-9.:-]+", host) or u.username is not None or u.password is not None:
        raise ConfigurationError("invalid_endpoint")
    if "?" in base or "#" in base or port == 0:
        raise ConfigurationError("invalid_endpoint")
    path = u.path.rstrip("/")
    if not re.fullmatch(r"(/[-A-Za-z0-9_.~]+)*", path) or any(x in (".","..") for x in path.split("/")):
        raise ConfigurationError("invalid_endpoint")
    if config.get("endpoint") and not path.endswith("/chat/completions"):
        raise ConfigurationError("full_endpoint_required")
    if not path.endswith("/chat/completions"):
        path += "/chat/completions"
    return host, port or 443, path

def _validate(config, seed=None):
    host, port, path = _endpoint(config)
    model = config.get("model")
    if not isinstance(model, str) or not MODEL.fullmatch(model):
        raise ConfigurationError("explicit_model_required")
    env = config.get("api_key_env")
    if not isinstance(env, str) or not ENV_NAME.fullmatch(env):
        raise ConfigurationError("explicit_credential_env_required")
    timeout = config.get("timeout_s")
    if timeout is None:
        timeout = 85.
    if type(timeout) not in (int,float) or not 0 < timeout <= 600:
        raise ConfigurationError("invalid_timeout")
    supported = config.get("supported_options", ())
    if supported is None:
        supported = ()
    if not isinstance(supported, (list,tuple)) or any(not isinstance(x,str) or x not in OPTIONS for x in supported):
        raise ConfigurationError("invalid_option_declaration")
    body = {"model": model, "stream": False, "n": 1}
    for key, maximum in (("temperature", 2),("top_p", 1)):
        value = config.get(key)
        if value is not None:
            if key not in supported:
                raise ConfigurationError("undeclared_" + key)
            if type(value) not in (int,float) or not 0 <= value <= maximum:
                raise ConfigurationError("invalid_" + key)
            body[key] = value
    if seed is not None:
        if "seed" not in supported:
            raise ConfigurationError("undeclared_seed")
        if type(seed) is not int or not -(2**63) <= seed < 2**63:
            raise ConfigurationError("invalid_seed")
        body["seed"] = seed
    limit = config.get("max_tokens")
    wire_field = config.get("max_tokens_field", "max_completion_tokens")
    if wire_field not in ("max_completion_tokens", "max_tokens"):
        raise ConfigurationError("invalid_max_tokens_field")
    if limit is not None:
        if type(limit) is not int or not 0 < limit <= 1_000_000:
            raise ConfigurationError("invalid_max_tokens")
        body[wire_field] = limit
    if config.get("require_model_match") is not None and type(config["require_model_match"]) is not bool:
        raise ConfigurationError("invalid_model_match_policy")
    return host, port, path, env, timeout, body

def _credential(env):
    value = os.environ.get(env)
    if not value or len(value) > 8192 or not re.fullmatch(r"[\x21-\x7e]+", value):
        return None
    return value

def probe(config):
    """Check configuration and credential availability locally, without network."""
    try:
        _, _, _, env, _, _ = _validate(config)
    except ConfigurationError as e:
        return _result("unsupported", error_class=e.code, metadata={"backend":"api", "live_probe":False})
    if not _credential(env):
        return _result("auth", error_class="missing_or_invalid_credential", metadata={"backend":"api","live_probe":False})
    return _result("ok", metadata={"backend":"api", "live_probe":False, "options_verified_remotely":False})

def _http_error(status, data):
    error = data.get("error") if isinstance(data, dict) else None
    code = error.get("code") if isinstance(error, dict) else None
    typ = error.get("type") if isinstance(error, dict) else None
    if 300 <= status < 400:
        return "transport_error", "redirect_rejected"
    if status in (401,403):
        return "auth", "http_auth"
    if status == 402 or code in ("insufficient_quota", "billing_hard_limit_reached") or typ == "insufficient_quota":
        return "quota", "insufficient_quota"
    if status == 429:
        return "quota", "rate_limit"
    if status == 404 or code in ("model_not_found","unsupported_parameter","unsupported_value"):
        return "unsupported", "model_endpoint_or_option_rejected"
    if status in (408,504):
        return "timeout", "http_timeout"
    if 400 <= status < 500:
        return "invalid", "http_request_rejected"
    return "transport_error", "http_server_error"

def generate(prompt, config, seed=None):
    """Perform exactly one POST when called explicitly by the execution runner."""
    try:
        host, port, path, env, timeout, body = _validate(config, seed)
    except ConfigurationError as e:
        return _result("unsupported", error_class=e.code)
    if not isinstance(prompt, str) or not prompt.strip():
        return _result("invalid", error_class="invalid_prompt")
    secret = _credential(env)
    if secret is None:
        return _result("auth", error_class="missing_or_invalid_credential")
    meta = {"backend":"api", "requested_model":body["model"],
            "request_options":dict((k, v) for k,v in body.items() if k not in ("model","n","stream")),
            "sampling_controls_confirmed":False}
    body["messages"] = [{"role":"user", "content":prompt}]
    connection = None
    try:
        payload = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8")
        connection = http.client.HTTPSConnection(host, port, timeout=timeout, context=ssl.create_default_context())
        connection.request("POST", path, body=payload, headers={
            "Authorization":"Bearer " + secret, "Content-Type":"application/json", "Accept":"application/json"})
        response = connection.getresponse()
        meta["http_status"] = response.status
        # Reject redirects without processing location or reading redirected content.
        if 300 <= response.status < 400:
            return _result("transport_error", error_class="redirect_rejected", metadata=meta)
        raw = response.read(BODY_LIMIT + 1)
        if len(raw) > BODY_LIMIT:
            return _result("transport_error", error_class="response_too_large", metadata=meta)
    except (TimeoutError, socket.timeout):
        return _result("timeout", error_class="network_timeout", metadata=meta)
    except (http.client.HTTPException, OSError, UnicodeError, ValueError):
        return _result("transport_error", error_class="network_or_tls_error", metadata=meta)
    finally:
        if connection is not None:
            try:
                connection.close()
            except OSError:
                pass
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        data = None
    status = meta["http_status"]
    if status != 200:
        state, detail = _http_error(status, data)
        return _result(state, error_class=detail, metadata=meta)
    if not isinstance(data, dict):
        return _result("event_error", error_class="invalid_response", metadata=meta)
    if data.get("error"):
        state, detail = _http_error(400, data)
        return _result(state, error_class=detail, metadata=meta)
    observed = data.get("model")
    if isinstance(observed, str) and MODEL.fullmatch(observed) and secret not in observed:
        meta["reported_model"] = observed
        meta["reported_model_id_matches_request"] = observed == body["model"]
    if config.get("require_model_match") and meta.get("reported_model_id_matches_request") is not True:
        return _result("reroute", error_class="reported_model_not_verified", metadata=meta)
    fp = data.get("system_fingerprint")
    if isinstance(fp,str) and re.fullmatch(r"fp_[0-9A-Fa-f]{6,64}", fp) and secret not in fp:
        meta["system_fingerprint"] = fp
    usage = data.get("usage")
    if isinstance(usage, dict):
        meta["usage"] = {k:usage[k] for k in ("prompt_tokens","completion_tokens","total_tokens")
                         if type(usage.get(k)) is int and usage[k]>=0}
    choices = data.get("choices")
    if not isinstance(choices,list) or len(choices)!=1 or not isinstance(choices[0],dict):
        return _result("event_error", error_class="expected_one_choice", metadata=meta)
    choice = choices[0]
    message = choice.get("message")
    if not isinstance(message,dict) or message.get("role") not in ("assistant",None):
        return _result("event_error", error_class="invalid_message", metadata=meta)
    reason = choice.get("finish_reason")
    if message.get("tool_calls") or message.get("function_call") or reason in ("tool_calls","function_call"):
        return _result("event_error", error_class="unexpected_tool_response", metadata=meta)
    if message.get("refusal") or reason == "content_filter":
        return _result("invalid", error_class="refusal_or_filter", metadata=meta)
    if reason == "length":
        return _result("invalid", error_class="completion_truncated", metadata=meta)
    if reason != "stop":
        return _result("event_error", error_class="unsupported_finish_reason", metadata=meta)
    reply = message.get("content")
    if not isinstance(reply,str) or not reply.strip():
        return _result("invalid", error_class="non_text_or_empty_reply", metadata=meta)
    if secret in reply:
        return _result("event_error", error_class="credential_in_response", metadata={"backend":"api"})
    return _result("ok", raw=reply, metadata=meta)

