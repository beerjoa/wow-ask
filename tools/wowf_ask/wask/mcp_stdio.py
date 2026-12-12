"""stdio MCP 서버들이 함께 쓰는 줄 단위 JSON-RPC 2.0 입출력과 응답 모양. 표준 라이브러리만 쓴다.

local, state, wiki, wowweb 서버가 이 모듈의 `serve` 를 그대로 쓴다. 프로토콜은 2025-03-26, 배치는 지원하지 않는다.
"""
from __future__ import annotations

import json
import sys

PROTOCOL = "2025-03-26"
# 읽기 전용 도구의 주석: 파괴 없음, 같은 인자면 같은 결과, 이 PC 밖과 통신 없음
ANN_READ = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
DEFAULT_MAX_LINE_BYTES = 1024 * 1024


def ok(mid, result):
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def err(mid, code, message):
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": message}}


def text_result(text: str, is_error: bool) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def serve(server, inp=None, out=None, max_line_bytes: int = DEFAULT_MAX_LINE_BYTES) -> None:
    """한 줄에 메시지 하나를 읽어 `server.handle(msg)` 의 응답을 한 줄로 쓴다. EOF 에서 끝난다."""
    inp = inp or sys.stdin.buffer
    out = out or sys.stdout.buffer
    while True:
        line = inp.readline(max_line_bytes + 1)
        if not line:
            return
        if len(line) > max_line_bytes and not line.endswith(b"\n"):
            while line and not line.endswith(b"\n"):      # 나머지 버림
                line = inp.readline(max_line_bytes)
            resp = err(None, -32600, "message too large")
        else:
            s = line.decode("utf-8", "replace").strip()
            if not s:
                continue
            try:
                msg = json.loads(s)
            except json.JSONDecodeError:
                resp = err(None, -32700, "Parse error")
            else:
                resp = err(None, -32600, "Batch not supported") if isinstance(msg, list) else server.handle(msg)
        if resp is not None:
            out.write(json.dumps(resp, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n")
            out.flush()
