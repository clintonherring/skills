#!/usr/bin/env python3
"""stop: once per dirty stretch, ask for a memory checkpoint."""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib import (  # noqa: E402
    clear_flag,
    conversation_id,
    emit,
    has_flag,
    load_config,
    read_stdin_json,
    repo_root,
    set_flag,
    try_push_all,
    try_push_decisions,
    try_push_facts,
    try_push_now,
)


def main() -> int:
    try:
        payload = read_stdin_json()
        root = repo_root()
        cfg = load_config(root)
        conv = conversation_id(payload)
        status = payload.get("status", "completed")
        if status != "completed":
            emit({})
            return 0
        if has_flag(root, cfg, conv, "decisions_touched"):
            if try_push_decisions(
                root, cfg, reason="stop", scope="all", conversation_id=conv
            ):
                clear_flag(root, cfg, conv, "decisions_touched")
        if has_flag(root, cfg, conv, "facts_touched"):
            if try_push_facts(root, cfg, reason="stop", scope="all"):
                clear_flag(root, cfg, conv, "facts_touched")
        if has_flag(root, cfg, conv, "now_touched"):
            if try_push_now(root, cfg, reason="stop", source="desktop", scope="all"):
                clear_flag(root, cfg, conv, "now_touched")
        # Last-resort full push if any memory sync flag remains
        if (
            has_flag(root, cfg, conv, "decisions_touched")
            or has_flag(root, cfg, conv, "facts_touched")
            or has_flag(root, cfg, conv, "now_touched")
        ):
            try_push_all(
                root,
                cfg,
                reason="stop-fallback",
                scope="all",
                conversation_id=conv,
            )
        if not has_flag(root, cfg, conv, "dirty_edits"):
            emit({})
            return 0
        if has_flag(root, cfg, conv, "nag_sent"):
            emit({})
            return 0
        set_flag(root, cfg, conv, "nag_sent")
        clear_flag(root, cfg, conv, "dirty_edits")
        emit(
            {
                "followup_message": (
                    "Memory checkpoint: update `memory/NOW.md` or `memory/overall/` "
                    "(and promote durable items to facts/decisions) before compaction."
                )
            }
        )
    except Exception:
        traceback.print_exc(file=sys.stderr)
        emit({})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
