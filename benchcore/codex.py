"""Codex CLI stateless adapter; exact historical flags, fresh empty workspace.

Reference: https://developers.openai.com/codex/cli/reference
CLI model is a requested slug, not an observed backend identity. The harness
does not control seed, temperature, top-p or completion length. probe()
validates locally; it does not run Codex or make a model request.
"""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

FLAGS = (
    "exec", "--ephemeral", "--ignore-user-config", "--no-subagents",
    "--disable", "shell_tool", "--disable", "unified_exec", "--disable", "plugins",
    "-c", 'web_search="disabled"', "-c", 'model_reasoning_effort="low"',
    "-m", "MODEL", "--sandbox", "read-only", "--skip-git-repo-check", "--json",
)

def _result(status, raw=None, error_class=None, metadata=None):
    return {"status":status, "raw":raw, "error_class":error_class,
            "metadata":metadata or {"backend":"codex"}}

def _validate(config, seed=None):
    model = config.get("model")
    if not isinstance(model,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_./:+@-]{0,191}",model):
        return "explicit_model_required", None, None
    if seed is not None or any(config.get(k) is not None for k in ("seed","temperature","top_p","max_tokens")):
        return "sampling_control_not_available", None, None
    timeout = config.get("timeout_s")
    if timeout is None:
        timeout = 85.
    if type(timeout) not in (int,float) or not 0 < timeout <=600:
        return "invalid_timeout", None, None
    binary = config.get("codex_path") or config.get("executable") or shutil.which("codex")
    if not isinstance(binary,(str,Path)) or not Path(binary).is_absolute():
        return "codex_executable_unavailable", None, None
    try:
        if not Path(binary).is_file() or not os.access(binary,os.X_OK):
            return "codex_executable_unavailable", None, None
    except (OSError,ValueError):
        return "codex_executable_unavailable", None, None
    return None, str(binary), timeout

def probe(config):
    error, _, _ = _validate(config)
    meta = {"backend":"codex","live_probe":False,"sampling_control":"not_available",
            "harness_flags":list(FLAGS)}
    return _result("unsupported",error_class=error,metadata=meta) if error else _result("ok",metadata=meta)

def _diagnosis(diag):
    if re.search(r"usage limit|insufficient_quota|out of credits|limit reached|exceeded your quota",diag):
        return "quota","insufficient_quota"
    if re.search(r"too many requests|rate limit|http 429",diag):
        return "quota","rate_limit"
    if re.search(r"unauthorized|authentication failed|not logged in|please log in",diag):
        return "auth","login_required"
    if re.search(r"model has been changed|switched to model|falling back to model|routed to a different model|model was changed",diag):
        return "reroute","routing_change_reported"
    if re.search(r"not supported|not available for|not found for|model does not exist|not have access|unsupported model|is unavailable for|invalid model|unexpected argument",diag):
        return "unsupported","model_or_harness_not_available"
    return None

def _parse(process, meta):
    try:
        events = [json.loads(line) for line in process.stdout.splitlines() if line.strip()]
        threads = [e.get("thread_id") for e in events if e["type"]=="thread.started"]
        turns = [e for e in events if e["type"]=="turn.completed"]
        items = [e["item"] for e in events if e["type"]=="item.completed"]
    except (ValueError,TypeError,KeyError,AttributeError,RecursionError):
        diag = _diagnosis(process.stderr.lower())
        return _result(diag[0],error_class=diag[1],metadata=meta) if diag else _result("event_error",error_class="invalid_jsonl",metadata=meta)
    diag = process.stderr.lower()
    error_events = [e for e in events if e["type"] in ("error","turn.failed")]
    error_items = [e for e in items if isinstance(e,dict) and e.get("type")=="error"]
    diag += " " + json.dumps(error_events + error_items).lower()
    status = _diagnosis(diag)
    if status:
        return _result(status[0],error_class=status[1],metadata=meta)
    if process.returncode:
        return _result("transport_error",error_class="codex_nonzero_exit",metadata=meta)
    if len(threads)!=1 or not isinstance(threads[0],str) or not threads[0] or len(turns)!=1:
        return _result("event_error",error_class="expected_one_session_and_turn",metadata=meta)
    if error_events or error_items:
        return _result("event_error",error_class="codex_error_event",metadata=meta)
    if any(not isinstance(e,dict) or e.get("type") not in ("agent_message","reasoning") for e in items):
        return _result("event_error",error_class="unexpected_tool_or_event",metadata=meta)
    replies = [e.get("text") for e in items if e.get("type")=="agent_message"]
    if len(replies)!=1 or not isinstance(replies[0],str) or not replies[0].strip():
        return _result("invalid",error_class="expected_one_text_reply",metadata=meta)
    usage = turns[0].get("usage")
    if isinstance(usage,dict):
        meta["usage"] = {k:usage[k] for k in ("input_tokens","cached_input_tokens","output_tokens","reasoning_output_tokens")
                         if type(usage.get(k)) is int and usage[k]>=0}
    meta["one_fresh_session_requested"]=True
    return _result("ok",raw=replies[0],metadata=meta)

def generate(prompt, config, seed=None):
    """Run one explicit Codex CLI execution with no shell or retry."""
    error,binary,timeout = _validate(config,seed)
    if error:
        return _result("unsupported",error_class=error)
    if not isinstance(prompt,str) or not prompt.strip() or "\0" in prompt:
        return _result("invalid",error_class="invalid_prompt")
    model = config["model"]
    meta = {"backend":"codex","requested_model":model,"requested_reasoning_effort":"low",
            "sampling_control":"not_available","harness_flags":list(FLAGS)}
    flags = [model if x=="MODEL" else x for x in FLAGS]
    try:
        with tempfile.TemporaryDirectory(prefix="stochastic-bench-") as workdir:
            args = [binary,*flags,"-C",workdir,"--",prompt]
            proc = subprocess.run(args,cwd=workdir,stdin=subprocess.DEVNULL,
                                  capture_output=True,text=True,timeout=timeout,check=False)
    except subprocess.TimeoutExpired:
        return _result("timeout",error_class="codex_timeout",metadata=meta)
    except (OSError,UnicodeError,ValueError):
        return _result("transport_error",error_class="codex_process_error",metadata=meta)
    return _parse(proc,meta)

