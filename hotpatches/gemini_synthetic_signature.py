"""
HOTPATCH: give OWUI's own synthetic tool calls a signature Gemini accepts.

Open WebUI 0.13 writes some context into the chat as tool history it made up
itself, not as calls the model asked for. The main one is automatic memory
recall (`preload_memory` -> `hidden_tool_result('recall_memories', ...)`),
used whenever "memories in system context" is on. Skills use the same helper.

Those calls never came from Gemini, so they carry no `thought_signature`, and
Gemini 3.x rejects the whole request:

    400 Function call is missing a thought_signature in functionCall parts.

Google documents a placeholder signature for exactly this case (calls that were
not produced by the model): "skip_thought_signature_validator". This patch adds
it at send time, only for requests to Google's endpoint, only on an assistant
message where no call already has a signature. Real Gemini signatures are left
untouched, and other providers never see it.

Verified 2026-11-29 against gemini-3.7-flash: a synthetic call without a
signature gets HTTP 400, the same call with the placeholder gets a normal reply.

Idempotent. Run:
    python hotpatches/gemini_synthetic_signature.py --owui-root /app/backend/open_webui
"""

import argparse
import pathlib
import sys

MARKER = "HOTPATCH gemini-synthetic-signature"

OLD = """    is_streaming_request = bool(payload.get('stream', False))
    if not is_streaming_request:
        payload.pop('stream_options', None)

    payload = JSONCodec.dumps(payload)
"""

NEW = """    # HOTPATCH gemini-synthetic-signature: OWUI's own hidden tool calls (memory
    # recall, skills) have no Gemini signature, and Gemini 3.x rejects them.
    # Google's documented placeholder lets them through. Real signatures untouched.
    if not is_responses and 'generativelanguage.googleapis.com' in request_url and 'messages' in payload:
        for message in payload['messages']:
            calls = message.get('tool_calls') if message.get('role') == 'assistant' else None
            if calls and not any(call.get('extra_content') for call in calls):
                calls[0]['extra_content'] = {'google': {'thought_signature': 'skip_thought_signature_validator'}}

    is_streaming_request = bool(payload.get('stream', False))
    if not is_streaming_request:
        payload.pop('stream_options', None)

    payload = JSONCodec.dumps(payload)
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--owui-root", default="/app/backend/open_webui")
    args = ap.parse_args()

    target = pathlib.Path(args.owui_root) / "routers" / "openai.py"
    src = target.read_text()

    if MARKER in src:
        print(f"already patched: {target}")
        return 0

    if src.count(OLD) != 1:
        print(f"ERROR: patch anchor not found exactly once in {target}", file=sys.stderr)
        print("Open WebUI upstream changed. Re-check generate_chat_completion.", file=sys.stderr)
        return 1

    backup = target.with_suffix(".py.pre-synthetic-sig-hotpatch.bak")
    if not backup.exists():
        backup.write_text(src)

    target.write_text(src.replace(OLD, NEW, 1))
    print(f"patched: {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
