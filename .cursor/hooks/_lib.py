#!/usr/bin/env python3
"""Shared helpers for agent-memory hooks and scripts."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any


def repo_root() -> Path:
    """Walk up from this file (or cwd) to find memory.config.json."""
    here = Path(__file__).resolve()
    for candidate in [here.parent.parent.parent, Path.cwd(), *Path.cwd().parents]:
        if (candidate / "memory.config.json").is_file():
            return candidate
    return Path.cwd()


def load_config(root: Path | None = None) -> dict[str, Any]:
    root = root or repo_root()
    path = root / "memory.config.json"
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def read_stdin_json() -> dict[str, Any]:
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def emit(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload))
    sys.stdout.flush()


def state_dir(root: Path | None = None, cfg: dict[str, Any] | None = None) -> Path:
    root = root or repo_root()
    cfg = cfg or load_config(root)
    path = root / cfg.get("state_dir", ".cursor/memory-state")
    path.mkdir(parents=True, exist_ok=True)
    return path


def conversation_id(payload: dict[str, Any]) -> str:
    return (
        str(payload.get("conversation_id") or "")
        or str(payload.get("session_id") or "")
        or "unknown"
    )


def flag_path(root: Path, cfg: dict[str, Any], conv_id: str, name: str) -> Path:
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in conv_id)[:120]
    return state_dir(root, cfg) / f"{name}-{safe}"


def set_flag(root: Path, cfg: dict[str, Any], conv_id: str, name: str, content: str = "1") -> None:
    path = flag_path(root, cfg, conv_id, name)
    path.write_text(content, encoding="utf-8")


def clear_flag(root: Path, cfg: dict[str, Any], conv_id: str, name: str) -> None:
    path = flag_path(root, cfg, conv_id, name)
    if path.exists():
        path.unlink()


def has_flag(root: Path, cfg: dict[str, Any], conv_id: str, name: str) -> bool:
    return flag_path(root, cfg, conv_id, name).is_file()


def read_text(path: Path, max_chars: int | None = None) -> str:
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    if max_chars is not None and len(text) > max_chars:
        return text[: max_chars - 20] + "\n…[truncated]\n"
    return text


def active_task_state(root: Path) -> str:
    active = root / "tasks" / "ACTIVE"
    if not active.is_file():
        return ""
    slug = active.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    if not slug:
        return ""
    name = slug[0].strip()
    if not name or "/" in name or "\\" in name or name.startswith("."):
        return f"(invalid ACTIVE slug: {name!r})"
    state = root / "tasks" / name / "state.md"
    if not state.is_file():
        return f"(ACTIVE={name}; no tasks/{name}/state.md)"
    return f"### Task `{name}`\n\n{read_text(state)}"


def estimate_tokens(text: str, chars_per_token: float) -> int:
    if not text:
        return 0
    return max(1, int(len(text) / max(chars_per_token, 1)))


def _file_from_cfg(cfg: dict[str, Any], key: str, default: str) -> str:
    return str(cfg.get("files", {}).get(key) or default).replace("\\", "/")


def build_restore_bundle(root: Path | None = None, cfg: dict[str, Any] | None = None) -> str:
    """Repo memory first, then overall; truncate from the end within budget."""
    root = root or repo_root()
    cfg = cfg or load_config(root)
    files = cfg.get("files", {})
    budget = int(cfg.get("budget_tokens", 3000))
    cpt = float(cfg.get("chars_per_token", 4))
    budget_chars = int(budget * cpt)

    sections: list[tuple[str, str]] = []

    now = read_text(root / _file_from_cfg(cfg, "now", "memory/NOW.md"))
    if now:
        sections.append(("NOW (current intent)", now))

    task = active_task_state(root)
    if task:
        sections.append(("Active task state", task))

    facts = read_text(root / _file_from_cfg(cfg, "facts", "memory/facts.md"))
    if facts:
        sections.append(("Durable facts", facts))

    decisions = read_text(root / _file_from_cfg(cfg, "decisions", "memory/decisions.md"))
    if decisions:
        sections.append(("Recent decisions", decisions))

    overall_now = read_text(root / _file_from_cfg(cfg, "overall_now", "memory/overall/NOW.md"))
    if overall_now:
        sections.append(("NOW (overall)", overall_now))

    overall_facts = read_text(
        root / _file_from_cfg(cfg, "overall_facts", "memory/overall/facts.md")
    )
    if overall_facts:
        sections.append(("Durable facts (overall)", overall_facts))

    overall_decisions = read_text(
        root / _file_from_cfg(cfg, "overall_decisions", "memory/overall/decisions.md")
    )
    if overall_decisions:
        sections.append(("Recent decisions (overall)", overall_decisions))

    if not sections:
        return ""

    parts: list[str] = ["## Restored project memory", ""]
    used = len("\n".join(parts))

    for title, body in sections:
        header = f"### {title}\n\n"
        footer = "\n"
        room = budget_chars - used - len(header) - len(footer)
        if room < 40:
            parts.append(f"### {title}\n\n…[omitted; budget exhausted]\n")
            break
        body = body.strip()
        if len(body) > room:
            body = body[: max(0, room - 15)].rstrip() + "\n…[truncated]"
        block = f"{header}{body}{footer}"
        parts.append(block)
        used += len(block)
        if used >= budget_chars:
            break

    return "\n".join(parts).rstrip() + "\n"


def workspace_roots(payload: dict[str, Any]) -> list[Path]:
    roots = payload.get("workspace_roots") or []
    out: list[Path] = []
    if isinstance(roots, list):
        for item in roots:
            try:
                out.append(Path(str(item)))
            except (TypeError, ValueError):
                continue
    if not out:
        out.append(repo_root())
    return out


def relative_posix(path: str, root: Path) -> str:
    try:
        return str(Path(path).resolve().relative_to(root.resolve())).replace("\\", "/")
    except Exception:
        return path.replace("\\", "/")


def _matches_cfg_file(path: str, root: Path, cfg: dict[str, Any], key: str, default: str) -> bool:
    rel_cfg = _file_from_cfg(cfg, key, default)
    rel = relative_posix(path, root)
    return rel == rel_cfg or rel.endswith("/" + rel_cfg)


def is_decisions_path(path: str, root: Path, cfg: dict[str, Any] | None = None) -> bool:
    cfg = cfg or load_config(root)
    return _matches_cfg_file(path, root, cfg, "decisions", "memory/decisions.md") or _matches_cfg_file(
        path, root, cfg, "overall_decisions", "memory/overall/decisions.md"
    )


def is_now_path(path: str, root: Path, cfg: dict[str, Any] | None = None) -> bool:
    cfg = cfg or load_config(root)
    return _matches_cfg_file(path, root, cfg, "now", "memory/NOW.md") or _matches_cfg_file(
        path, root, cfg, "overall_now", "memory/overall/NOW.md"
    )


def is_facts_path(path: str, root: Path, cfg: dict[str, Any] | None = None) -> bool:
    cfg = cfg or load_config(root)
    return _matches_cfg_file(path, root, cfg, "facts", "memory/facts.md") or _matches_cfg_file(
        path, root, cfg, "overall_facts", "memory/overall/facts.md"
    )


def memory_scope_for_path(path: str, root: Path, cfg: dict[str, Any] | None = None) -> str | None:
    """Return 'overall', 'repo', or None."""
    cfg = cfg or load_config(root)
    rel = relative_posix(path, root)
    for key, default in (
        ("overall_now", "memory/overall/NOW.md"),
        ("overall_facts", "memory/overall/facts.md"),
        ("overall_decisions", "memory/overall/decisions.md"),
    ):
        target = _file_from_cfg(cfg, key, default)
        if rel == target or rel.endswith("/" + target):
            return "overall"
    for key, default in (
        ("now", "memory/NOW.md"),
        ("facts", "memory/facts.md"),
        ("decisions", "memory/decisions.md"),
    ):
        target = _file_from_cfg(cfg, key, default)
        if rel == target or rel.endswith("/" + target):
            return "repo"
    return None


def nocodb_env_ready(cfg: dict[str, Any]) -> bool:
    n = cfg.get("nocodb", {})
    required = (
        n.get("base_url_env", "NOCODB_BASE_URL"),
        n.get("token_env", "NOCODB_TOKEN"),
        n.get("facts_table_env", "NOCODB_FACTS_TABLE"),
        n.get("decisions_table_env", "NOCODB_DECISIONS_TABLE"),
    )
    return all(bool(os.environ.get(str(name) or "")) for name in required)


def nocodb_now_ready(cfg: dict[str, Any]) -> bool:
    n = cfg.get("nocodb", {})
    base_ok = bool(os.environ.get(str(n.get("base_url_env", "NOCODB_BASE_URL") or "")))
    token_ok = bool(os.environ.get(str(n.get("token_env", "NOCODB_TOKEN") or "")))
    now_env = os.environ.get(str(n.get("now_table_env", "NOCODB_NOW_TABLE") or ""), "")
    now_cfg = str(n.get("now_table") or "")
    return base_ok and token_ok and bool(now_env or now_cfg)


def _run_nocodb_cmd(
    root: Path,
    cfg: dict[str, Any],
    command: str,
    *,
    reason: str,
    extra_args: list[str] | None = None,
) -> bool:
    script = root / "scripts" / "nocodb_sync.py"
    if not script.is_file():
        return False
    timeout = float(cfg.get("nocodb", {}).get("push_timeout_sec") or 45)
    cmd = [sys.executable, str(script), command, *(extra_args or [])]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            msg = (proc.stderr or proc.stdout or "").strip()[:300]
            if msg:
                print(f"nocodb {command} failed ({reason}): {msg}", file=sys.stderr)
            return False
        return True
    except Exception as exc:  # noqa: BLE001 — hooks must fail open
        print(f"nocodb {command} error ({reason}): {exc}", file=sys.stderr)
        return False


def try_push_decisions(
    root: Path | None = None,
    cfg: dict[str, Any] | None = None,
    *,
    reason: str = "",
    scope: str = "repo",
    conversation_id: str = "",
) -> bool:
    root = root or repo_root()
    cfg = cfg or load_config(root)
    if cfg.get("nocodb", {}).get("auto_push_decisions", True) is False:
        return False
    if not nocodb_env_ready(cfg):
        return False
    extra = ["--scope", scope]
    conv = (conversation_id or "").strip()
    if conv:
        extra.extend(["--conversation-id", conv])
    return _run_nocodb_cmd(
        root, cfg, "push-decisions", reason=reason, extra_args=extra
    )


def try_push_facts(
    root: Path | None = None,
    cfg: dict[str, Any] | None = None,
    *,
    reason: str = "",
    scope: str = "repo",
) -> bool:
    root = root or repo_root()
    cfg = cfg or load_config(root)
    if cfg.get("nocodb", {}).get("auto_push_facts", True) is False:
        return False
    if not nocodb_env_ready(cfg):
        return False
    return _run_nocodb_cmd(
        root, cfg, "push-facts", reason=reason, extra_args=["--scope", scope]
    )


def try_push_now(
    root: Path | None = None,
    cfg: dict[str, Any] | None = None,
    *,
    reason: str = "",
    source: str = "desktop",
    scope: str = "repo",
) -> bool:
    root = root or repo_root()
    cfg = cfg or load_config(root)
    if cfg.get("nocodb", {}).get("auto_push_now", True) is False:
        return False
    if not nocodb_now_ready(cfg):
        return False
    return _run_nocodb_cmd(
        root,
        cfg,
        "push-now",
        reason=reason,
        extra_args=["--source", source, "--scope", scope],
    )


def try_push_all(
    root: Path | None = None,
    cfg: dict[str, Any] | None = None,
    *,
    reason: str = "",
    source: str = "desktop",
    scope: str = "all",
    conversation_id: str = "",
) -> bool:
    root = root or repo_root()
    cfg = cfg or load_config(root)
    if not nocodb_env_ready(cfg):
        return False
    extra = ["--source", source, "--scope", scope]
    conv = (conversation_id or "").strip()
    if conv:
        extra.extend(["--conversation-id", conv])
    return _run_nocodb_cmd(
        root,
        cfg,
        "push-all",
        reason=reason,
        extra_args=extra,
    )


def try_pull_diff(
    root: Path | None = None,
    cfg: dict[str, Any] | None = None,
    *,
    reason: str = "",
    scope: str = "all",
) -> bool:
    root = root or repo_root()
    cfg = cfg or load_config(root)
    if not nocodb_env_ready(cfg):
        return False
    return _run_nocodb_cmd(
        root, cfg, "pull-diff", reason=reason, extra_args=["--scope", scope]
    )
