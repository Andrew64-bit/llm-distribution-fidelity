"""Loopback-only Ollama adapter; never starts a server, downloads weights, or follows redirects."""
from __future__ import annotations

import copy
import hashlib
import http.client
import json
import math
import re
from threading import RLock
from urllib.parse import urlsplit

DEFAULT_URL = "http://127.0.0.1:11434"
_MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*(?:/[A-Za-z0-9][A-Za-z0-9_.-]*)?(?::[A-Za-z0-9][A-Za-z0-9_.-]*)?")
_DIGEST = re.compile(r"(?:sha256:)?([a-fA-F0-9]{64})")
_MAX_RESPONSE = 8 * 1024 * 1024
_PATHS = {"/api/version", "/api/tags", "/api/show", "/api/generate"}
_DEFAULTS = dict(temperature=1.0, top_p=1.0, top_k=0, min_p=0.0, repeat_penalty=1.0,
                 repeat_last_n=0, presence_penalty=0.0, frequency_penalty=0.0)
_CACHE: dict = {}
_LOCK = RLock()


class AdapterError(Exception):
    def __init__(self, kind: str, **metadata):
        super().__init__(kind)  # Do not log raw service diagnostics or request text.
        self.kind = kind
        self.metadata = metadata


def _result(raw=None, error_class=None, **metadata):
    return dict(status="error" if error_class else "ok", raw=raw, error_class=error_class,
                metadata={"backend": "ollama", **metadata})


def _endpoint(url):
    if not isinstance(url, str) or re.search(r"[\x00-\x20\x7f]", url):
        raise AdapterError("invalid_endpoint")
    try:
        p = urlsplit(url)
        port = p.port
    except ValueError:
        raise AdapterError("invalid_endpoint") from None
    if (p.scheme != "http" or p.hostname not in ("127.0.0.1", "::1", "localhost")
            or p.username is not None or p.password is not None or p.query or p.fragment
            or p.path not in ("", "/") or (port is not None and not 1 <= port <= 65535)
            or not re.fullmatch(r"(?:localhost|127\.0\.0\.1|\[::1\])(?::[0-9]{1,5})?", p.netloc, re.I)):
        raise AdapterError("non_loopback_endpoint")
    # Do not resolve "localhost": connect directly to a numeric loopback address.
    return ("127.0.0.1" if p.hostname == "localhost" else p.hostname, port or 11434)


def _name(value):
    if not isinstance(value, str) or len(value) > 160 or not _MODEL.fullmatch(value):
        raise AdapterError("invalid_model")
    if re.search(r"(?:^|[:/._-])cloud(?:$|[:/._-])", value, re.I):
        raise AdapterError("remote_model_refused")
    return value if ":" in value else value + ":latest"


def _digest(value):
    m = _DIGEST.fullmatch(value) if isinstance(value, str) else None
    return m.group(1).lower() if m else None


def _number(key, v, lo, hi, want_int=False):
    if type(v) not in ((int,) if want_int else (int, float)):
        raise AdapterError("invalid_config", field=key)
    if not lo <= v <= hi or not math.isfinite(v):
        raise AdapterError("invalid_config", field=key)
    return int(v) if want_int else float(v)


def _bool(config, key, default):
    v = config.get(key, default)
    if type(v) is not bool:
        raise AdapterError("invalid_config", field=key)
    return v


def _config(c):
    if not isinstance(c, dict):
        raise AdapterError("invalid_config")
    if c.get("api_key_env") or c.get("api_key") or c.get("authorization"):
        raise AdapterError("credentials_not_used")
    base_url = c.get("base_url") or c.get("endpoint") or DEFAULT_URL
    if c.get("base_url") and c.get("endpoint") and _endpoint(c["base_url"]) != _endpoint(c["endpoint"]):
        raise AdapterError("invalid_config", field="endpoint")
    origin = _endpoint(base_url)
    model = _name(c.get("model"))
    timeout = _number("timeout_s", c.get("timeout_s", 120), .1, 1800)
    ranges = {"temperature": (0, 10, False), "top_k": (0, 100000, True),
              "top_p": (.00001, 1, False), "min_p": (0, 1, False),
              "repeat_penalty": (.00001, 10, False), "repeat_last_n": (-1, 1000000, True),
              "presence_penalty": (-2, 2, False), "frequency_penalty": (-2, 2, False)}
    opts = {k: _number(k, c.get(k, _DEFAULTS[k]), *ranges[k]) for k in ranges}
    if "num_predict" in c and "max_tokens" in c and c["num_predict"] != c["max_tokens"]:
        raise AdapterError("invalid_config", field="num_predict")
    opts["num_predict"] = _number("num_predict", c.get("num_predict", c.get("max_tokens", 64)), 1, 8192, True)
    if "num_ctx" in c:
        opts["num_ctx"] = _number("num_ctx", c["num_ctx"], 128, 1048576, True)
    think = c.get("think", False)
    if think is not None and type(think) is not bool and not (isinstance(think, str) and re.fullmatch(r"[a-z][a-z0-9_-]{0,20}", think)):
        raise AdapterError("invalid_config", field="think")
    logprobs = _bool(c, "logprobs", False)
    top = _number("top_logprobs", c.get("top_logprobs", 5 if logprobs else 0), 0, 20, True)
    if top and not logprobs:
        raise AdapterError("invalid_config", field="top_logprobs")
    one_token = _bool(c, "one_token_diagnostic", False)
    if one_token and (opts["num_predict"] != 1 or think is not False):
        raise AdapterError("invalid_config", field="one_token_diagnostic")
    expected = c.get("expected_digest")
    if expected is not None and _digest(expected) is None:
        raise AdapterError("invalid_config", field="expected_digest")
    return dict(origin=origin, model=model, timeout=timeout, opts=opts, think=think,
                raw_prompt=_bool(c, "raw", False), logprobs=logprobs, top=top,
                expected_digest=_digest(expected), one_token_diagnostic=one_token)


def _request(origin, timeout, path, body=None):
    if path not in _PATHS or origin[0] not in ("127.0.0.1", "::1"):
        raise AdapterError("non_loopback_endpoint")
    conn = http.client.HTTPConnection(*origin, timeout=timeout)
    try:
        data = json.dumps(body, ensure_ascii=False, allow_nan=False).encode("utf-8") if body is not None else None
        headers = {"Accept": "application/json", "Connection": "close"}
        if data is not None:
            headers["Content-Type"] = "application/json"
        conn.request("GET" if data is None else "POST", path, body=data, headers=headers)
        r = conn.getresponse()
        if 300 <= r.status <= 399:
            raise AdapterError("redirect_refused", http_status=r.status)
        if r.status != 200:
            kind = {400:"runtime_rejected_request",401:"authentication",403:"authentication",404:"not_found",
                    408:"timeout",429:"rate_limit",503:"runtime_unavailable",504:"timeout"}.get(r.status,"http_error")
            raise AdapterError(kind, http_status=r.status)
        data = r.read(_MAX_RESPONSE + 1)
        if len(data) > _MAX_RESPONSE:
            raise AdapterError("response_too_large")
        value = json.loads(data)
        if not isinstance(value, dict):
            raise AdapterError("invalid_response")
        if value.get("error"):
            raise AdapterError("runtime_error")
        return value
    except TimeoutError:
        raise AdapterError("timeout") from None
    except (OSError, http.client.HTTPException):
        raise AdapterError("transport") from None
    except (ValueError, UnicodeError, RecursionError):
        raise AdapterError("invalid_response") from None
    finally:
        conn.close()


def _is_remote(d):
    return any(d.get(k) for k in ("remote_host", "remote_model", "remote", "cloud", "is_remote", "is_cloud")) or (
        isinstance(d.get("modelfile"), str) and bool(re.search(r"^\s*FROM\s+(?:https?://|[^ \r\n]*:cloud(?:\s|$))", d["modelfile"], re.I | re.M))
    )


def _safe_piece(v, length=80):
    return v if isinstance(v, str) and len(v) <= length and re.fullmatch(r"[A-Za-z0-9_ +:.-]+", v) else None


def _text_hash(value):
    return hashlib.sha256(value.encode()).hexdigest() if isinstance(value, str) and value else None


def _fingerprint(c):
    origin, timeout, model = c["origin"], c["timeout"], c["model"]
    version = _request(origin, timeout, "/api/version").get("version")
    if not isinstance(version, str) or len(version) > 80 or not re.fullmatch(r"[0-9][A-Za-z0-9_.+-]*", version):
        raise AdapterError("invalid_runtime_version")
    tags = _request(origin, timeout, "/api/tags").get("models")
    if not isinstance(tags, list):
        raise AdapterError("invalid_local_inventory")
    def matches(tag):
        if not isinstance(tag, dict):
            return False
        return model in [(v if ":" in v else v + ":latest")
                         for v in (tag.get("name"), tag.get("model")) if isinstance(v,str)]
    matched = [tag for tag in tags if matches(tag)]
    if not matched:
        raise AdapterError("model_not_installed")
    if len(matched) != 1:
        raise AdapterError("ambiguous_local_model")
    tag = matched[0]
    if _is_remote(tag):
        raise AdapterError("remote_model_refused")
    digest = _digest(tag.get("digest"))
    size = tag.get("size")
    if not digest or type(size) is not int or size <= 0:
        raise AdapterError("local_model_unverified")
    if c["expected_digest"] and digest != c["expected_digest"]:
        raise AdapterError("model_digest_mismatch")
    show = _request(origin, timeout, "/api/show", {"model": model})
    if _is_remote(show):
        raise AdapterError("remote_model_refused")
    details = show.get("details", {})
    tag_details = tag.get("details", {})
    if not isinstance(details, dict) or not isinstance(tag_details,dict):
        raise AdapterError("invalid_local_inventory")
    if _is_remote(details) or _is_remote(tag_details):
        raise AdapterError("remote_model_refused")
    details = {**tag_details, **details}
    file_format = _safe_piece(details.get("format"))
    if not file_format or file_format.lower() not in ("gguf", "safetensors", "mlx"):
        raise AdapterError("local_model_unverified")
    caps = show.get("capabilities")
    if isinstance(caps, list) and caps and "completion" not in caps:
        raise AdapterError("unsupported_model_task")
    thinking = show.get("thinking")
    if not isinstance(thinking,dict):
        thinking = {}
    values = thinking.get("values")
    values = [v for v in values if type(v) is bool or _safe_piece(v,32)] if isinstance(values,list) else None
    return dict(model=model, runtime_version=version, model_digest=digest, model_size_bytes=size,
                model_format=file_format, quantization=_safe_piece(details.get("quantization_level")),
                model_family=_safe_piece(details.get("family")),
                capabilities=[v for v in caps if _safe_piece(v,32)] if isinstance(caps,list) else None,
                reported_thinking_values=values, template_sha256=_text_hash(show.get("template")),
                system_sha256=_text_hash(show.get("system")), local_boundary="numeric_loopback_installed_model")


def _runtime(c, refresh=False):
    key = c["origin"], c["model"]
    with _LOCK:
        value = _CACHE.get(key)
        if value is None or refresh:
            _CACHE.pop(key,None)
            value = _fingerprint(c)
            if len(_CACHE) >= 16:
                _CACHE.pop(next(iter(_CACHE)))
            _CACHE[key] = value
        if c["expected_digest"] and value["model_digest"] != c["expected_digest"]:
            raise AdapterError("model_digest_mismatch")
        values=value["reported_thinking_values"]
        caps=value["capabilities"]
        if c["think"] not in (None, False) and (
            isinstance(caps,list) and "thinking" not in caps
        ):
            raise AdapterError("unsupported_thinking_setting")
        if c["think"] is not None and isinstance(values,list) and not any(
            type(v) is type(c["think"]) and v == c["think"] for v in values
        ) and not (c["think"] is False and "thinking" not in (caps or [])):
            raise AdapterError("unsupported_thinking_setting")
        return copy.deepcopy(value)


def probe(config: dict) -> dict:
    """Discover installed model and server metadata without generation; requires a running local daemon."""
    try:
        c = _config(config)
        return _result(**_runtime(c, refresh=True))
    except AdapterError as e:
        return _result(error_class=e.kind, **e.metadata)


def _bounded_logprobs(result, t):
    rows = result.get("logprobs")
    if not isinstance(rows, list) or not rows:
        return None, False
    clipped = len(rows)>32
    def clean(row):
        nonlocal clipped
        if not isinstance(row, dict):
            clipped=True
            return None
        token, lp = row.get("token"), row.get("logprob")
        if not isinstance(token,str) or len(token)>256 or type(lp) not in (int,float) or not -1e20 <= lp <= 1e20:
            clipped=True
            return None
        out=dict(token=token,logprob=float(lp))
        bs=row.get("bytes")
        if isinstance(bs,list) and len(bs)<=256 and all(type(b) is int and 0<=b<=255 for b in bs):
            out["bytes"]=bs
        elif bs is not None:
            clipped=True
        return out
    out=[]
    for i, row in enumerate(rows[:32]):
        item=clean(row)
        if item is None:
            continue
        item["position"]=i
        alts=row.get("top_logprobs")
        if isinstance(alts,list):
            clipped=clipped or len(alts)>t
            item["top_logprobs"]=[alt for a in alts[:t] if (alt:=clean(a)) is not None]
        out.append(item)
    return out or None, clipped


def generate(prompt: str, config: dict, seed: int | None) -> dict:
    """Generate one response without retaining reasoning or accepting partial text as an outcome."""
    metadata = {}
    try:
        c = _config(config)
        if not isinstance(prompt,str) or not prompt.strip() or len(prompt) > 200000:
            raise AdapterError("invalid_prompt")
        try:
            prompt.encode("utf-8")
        except UnicodeError:
            raise AdapterError("invalid_prompt") from None
        if seed is not None:
            _number("seed",seed,0,2147483647,True)
        metadata.update(_runtime(c), request_options=dict(c["opts"]), requested_thinking=c["think"],
                        raw_prompt=c["raw_prompt"], requested_seed=seed, one_token_diagnostic=c["one_token_diagnostic"],
                        seed_control="sent_to_runtime_not_verified" if seed is not None else "runtime_default",
                        logprobs_requested=c["logprobs"], top_logprobs_requested=c["top"])
        options=dict(c["opts"])
        if seed is not None:
            options["seed"]=seed
        body = dict(model=c["model"],prompt=prompt,stream=False,raw=c["raw_prompt"],options=options,
                    logprobs=c["logprobs"],top_logprobs=c["top"])
        supported = ("thinking" in (metadata["capabilities"] or [])
                     or False in (metadata["reported_thinking_values"] or []))
        if c["think"] is not None and (c["think"] is not False or supported):
            body["think"]=c["think"]
        metadata["thinking_option_sent"] = "think" in body
        metadata["thinking_value_sent"] = body.get("think")
        result = _request(c["origin"],c["timeout"],"/api/generate",body)
        if _is_remote(result):
            raise AdapterError("remote_model_refused")
        returned = result.get("model")
        if not isinstance(returned,str) or _name(returned) != c["model"]:
            raise AdapterError("unexpected_response_model")
        thought = result.get("thinking")
        metadata["reported_thinking"]=bool(isinstance(thought,str) and thought.strip())
        for key in ("eval_count","prompt_eval_count","prompt_eval_cached_count","total_duration",
                    "eval_duration","load_duration","prompt_eval_duration"):
            if type(result.get(key)) is int and result[key]>=0:
                metadata[key]=result[key]
        reason = result.get("done_reason")
        metadata["done_reason"]=_safe_piece(reason,32)
        if result.get("done") is not True:
            raise AdapterError("incomplete_response")
        raw = result.get("response")
        if not isinstance(raw,str) or len(raw)>100000:
            raise AdapterError("invalid_response")
        at_cap = reason in ("length","max_tokens","max_length","num_predict")
        if at_cap and not c["one_token_diagnostic"]:
            raise AdapterError("truncated")
        if not at_cap and reason not in ("stop","eos","stop_sequence"):
            # Some legacy responses omit done_reason. Fail closed: completion semantics were not measured.
            raise AdapterError("unknown_stop_reason")
        if c["one_token_diagnostic"]:
            if not (type(result.get("eval_count")) is int and result["eval_count"] == 1
                    and not metadata["reported_thinking"] and raw.strip()):
                raise AdapterError("one_token_unverified")
            metadata["capped_one_token"]=at_cap
            metadata["answer_scope"]="one_token_diagnostic_not_unrestricted_completion"
        if c["logprobs"]:
            rows, clipped = _bounded_logprobs(result,c["top"])
            metadata.update(logprobs=rows, logprobs_available=rows is not None, logprobs_clipped=clipped,
                            logprobs_stage="unknown_pre_vs_post_sampling_filters",
                            logprobs_scope="runtime_output_token_trace_not_readout_probability")
        if not raw.strip() and metadata["reported_thinking"]:
            raise AdapterError("no_answer_thinking_only")
        return _result(raw=raw,**metadata)
    except AdapterError as e:
        return _result(error_class=e.kind,**(metadata | e.metadata))
