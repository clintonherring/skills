#!/usr/bin/env python3
"""Sync memory files with NocoDB Agent Memory base (repo + overall scopes)."""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

DEFAULT_PROJECT = "clintonherring/skills"
DEFAULT_OVERALL = "overall"
EMPTY_FACTS_HEADER = """# Durable facts

<!-- Project-scoped facts for NocoDB Agent Memory. -->

| Key | Value | Updated |
| --- | --- | --- |
"""
EMPTY_DECISIONS_HEADER = """# Recent decisions

<!-- Newest first. -->

| Date | Decision | Rationale |
| --- | --- | --- |
"""


class NocoClient:
    def __init__(self, base_url: str, token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token

    def request(
        self,
        method: str,
        path: str,
        body: Any | None = None,
        retries: int = 3,
    ) -> Any:
        url = f"{self.base_url}{path}"
        data = None if body is None else json.dumps(body).encode("utf-8")
        headers = {
            "xc-token": self.token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        last_err: Exception | None = None
        for attempt in range(retries):
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    raw = resp.read().decode("utf-8")
                    return json.loads(raw) if raw.strip() else {}
            except urllib.error.HTTPError as exc:
                last_err = exc
                if exc.code == 429 and attempt + 1 < retries:
                    time.sleep(2**attempt)
                    continue
                if exc.code == 422 and method == "GET":
                    return {"list": []}
                detail = exc.read().decode("utf-8", errors="replace")[:500]
                raise RuntimeError(f"HTTP {exc.code} {path}: {detail}") from exc
            except urllib.error.URLError as exc:
                last_err = exc
                if attempt + 1 < retries:
                    time.sleep(2**attempt)
                    continue
                raise
        raise RuntimeError(str(last_err))

    def list_records(
        self,
        table_id: str,
        limit: int = 200,
        *,
        where: str | None = None,
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        offset = 0
        while True:
            params: dict[str, Any] = {"limit": limit, "offset": offset}
            if where:
                params["where"] = where
            q = urllib.parse.urlencode(params)
            page = self.request("GET", f"/tables/{table_id}/records?{q}")
            rows = page.get("list") if isinstance(page, dict) else None
            if rows is None and isinstance(page, list):
                rows = page
            rows = rows or []
            if not rows:
                break
            out.extend(rows)
            if len(rows) < limit:
                break
            offset += limit
        return out

    def create_records(self, table_id: str, rows: list[dict[str, Any]]) -> Any:
        return self.request("POST", f"/tables/{table_id}/records", rows)

    def update_records(self, table_id: str, rows: list[dict[str, Any]]) -> Any:
        return self.request("PATCH", f"/tables/{table_id}/records", rows)

    def get_table_meta(self, table_id: str) -> Any:
        try:
            return self.request("GET", f"/meta/tables/{table_id}")
        except RuntimeError:
            return self.request("GET", f"/tables/{table_id}")


def load_cfg(root: Path | None = None) -> dict[str, Any]:
    base = root or ROOT
    with (base / "memory.config.json").open(encoding="utf-8") as fh:
        return json.load(fh)


def env_from_cfg(cfg: dict[str, Any]) -> tuple[str, str, str, str, str]:
    n = cfg.get("nocodb", {})
    base = os.environ.get(n.get("base_url_env", "NOCODB_BASE_URL"), "")
    token = os.environ.get(n.get("token_env", "NOCODB_TOKEN"), "")
    facts = os.environ.get(n.get("facts_table_env", "NOCODB_FACTS_TABLE"), "")
    decisions = os.environ.get(n.get("decisions_table_env", "NOCODB_DECISIONS_TABLE"), "")
    now = os.environ.get(n.get("now_table_env", "NOCODB_NOW_TABLE"), "") or str(
        n.get("now_table") or ""
    )
    return base, token, facts, decisions, now


def require_client(cfg: dict[str, Any]) -> tuple[NocoClient, str, str]:
    base, token, facts, decisions, _now = env_from_cfg(cfg)
    missing = [
        name
        for name, val in (
            ("NOCODB_BASE_URL", base),
            ("NOCODB_TOKEN", token),
            ("NOCODB_FACTS_TABLE", facts),
            ("NOCODB_DECISIONS_TABLE", decisions),
        )
        if not val
    ]
    if missing:
        raise SystemExit(f"Missing env: {', '.join(missing)}")
    return NocoClient(base, token), facts, decisions


def require_now_table(cfg: dict[str, Any]) -> tuple[NocoClient, str]:
    base, token, _facts, _decisions, now = env_from_cfg(cfg)
    missing = [
        name
        for name, val in (
            ("NOCODB_BASE_URL", base),
            ("NOCODB_TOKEN", token),
            ("NOCODB_NOW_TABLE or nocodb.now_table", now),
        )
        if not val
    ]
    if missing:
        raise SystemExit(f"Missing env/config: {', '.join(missing)}")
    return NocoClient(base, token), now


def repo_project(cfg: dict[str, Any]) -> str:
    return str(cfg.get("nocodb", {}).get("project") or DEFAULT_PROJECT)


def overall_project(cfg: dict[str, Any]) -> str:
    return str(cfg.get("nocodb", {}).get("overall_project") or DEFAULT_OVERALL)


def file_rel(cfg: dict[str, Any], key: str, default: str) -> str:
    return str(cfg.get("files", {}).get(key) or default).replace("\\", "/")


def path_for_scope(cfg: dict[str, Any], kind: str, scope: str) -> Path:
    """kind in now|facts|decisions; scope in repo|overall."""
    if scope == "overall":
        key = f"overall_{kind}"
        defaults = {
            "now": "memory/overall/NOW.md",
            "facts": "memory/overall/facts.md",
            "decisions": "memory/overall/decisions.md",
        }
    else:
        key = kind
        defaults = {
            "now": "memory/NOW.md",
            "facts": "memory/facts.md",
            "decisions": "memory/decisions.md",
        }
    return ROOT / file_rel(cfg, key, defaults[kind])


def project_for_scope(cfg: dict[str, Any], scope: str) -> str:
    return overall_project(cfg) if scope == "overall" else repo_project(cfg)


def scopes_from_arg(scope: str) -> list[str]:
    if scope == "all":
        return ["repo", "overall"]
    if scope in ("repo", "overall"):
        return [scope]
    raise SystemExit(f"Invalid --scope {scope!r} (use repo|overall|all)")


def expected_columns() -> dict[str, list[str]]:
    path = ROOT / "nocodb" / "tables.csv"
    by_table: dict[str, list[str]] = {}
    with path.open(encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            by_table.setdefault(row["table"], []).append(row["column"])
    return by_table


def _print_table_contract(
    client: NocoClient, label: str, tid: str, expected: dict[str, list[str]]
) -> None:
    meta = client.get_table_meta(tid)
    cols = []
    if isinstance(meta, dict):
        columns = meta.get("columns") or meta.get("fields") or []
        for col in columns:
            if isinstance(col, dict):
                cols.append(
                    str(col.get("title") or col.get("column_name") or col.get("name") or "")
                )
    print(f"\nLive table {label} ({tid}) columns:")
    for c in cols:
        print(f"  - {c}")
    missing = [c for c in expected.get(label, []) if c not in cols]
    if missing:
        print(f"  MISSING (writes to these will silently blank): {missing}")
    else:
        print("  matches contract")


def cmd_check(cfg: dict[str, Any]) -> int:
    client, facts_id, decisions_id = require_client(cfg)
    expected = expected_columns()
    print("Expected columns from nocodb/tables.csv:")
    for table, cols in expected.items():
        print(f"  {table}: {', '.join(cols)}")
    for label, tid in (("facts", facts_id), ("decisions", decisions_id)):
        _print_table_contract(client, label, tid, expected)
    _base, _token, _facts, _decisions, now_id = env_from_cfg(cfg)
    if now_id:
        _print_table_contract(client, "now", now_id, expected)
    else:
        print("\nnow table: not configured (set NOCODB_NOW_TABLE or nocodb.now_table)")
    return 0


def remote_record_id(row: dict[str, Any]) -> str | int | None:
    if row.get("Id") is not None:
        return row["Id"]
    if row.get("id") is not None:
        return row["id"]
    return None


def parse_facts_md(text: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        if cells[0].lower() == "key" or set(cells[0]) <= {"-", ":"}:
            continue
        rows.append(
            {
                "Key": cells[0].replace("\\|", "|"),
                "Value": cells[1].replace("\\|", "|") if len(cells) > 1 else "",
                "Updated": cells[2] if len(cells) > 2 else "",
            }
        )
    return rows


def facts_to_markdown(rows: list[dict[str, Any]], *, overall: bool = False) -> str:
    title = "# Durable facts (overall)" if overall else "# Durable facts"
    note = (
        "<!-- Cross-repo truths. Project=overall in NocoDB Agent Memory. -->"
        if overall
        else "<!-- Project-scoped facts for NocoDB Agent Memory. -->"
    )
    lines = [
        title,
        "",
        note,
        "",
        "| Key | Value | Updated |",
        "| --- | --- | --- |",
    ]
    for row in rows:
        key = str(row.get("Key") or row.get("key") or "").replace("|", "\\|")
        value = (
            str(row.get("Value") or row.get("value") or "")
            .replace("|", "\\|")
            .replace("\n", " ")
        )
        updated = str(row.get("Updated") or row.get("updated") or "")
        if not key:
            continue
        lines.append(f"| {key} | {value} | {updated} |")
    lines.append("")
    return "\n".join(lines)


def parse_decisions_md(text: str) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3:
            continue
        if cells[0].lower() == "date" or set(cells[0]) <= {"-", ":"}:
            continue
        rows.append(
            {
                "Date": cells[0],
                "Decision": cells[1],
                "Rationale": cells[2] if len(cells) > 2 else "",
            }
        )
    return rows


def decisions_to_markdown(rows: list[dict[str, Any]], *, overall: bool = False) -> str:
    title = "# Recent decisions (overall)" if overall else "# Recent decisions"
    note = (
        "<!-- Newest first. Cross-repo choices. Project=overall in NocoDB. -->"
        if overall
        else "<!-- Newest first. Push durable rows to NocoDB Agent Memory → decisions table. -->"
    )
    lines = [
        title,
        "",
        note,
        "",
        "| Date | Decision | Rationale |",
        "| --- | --- | --- |",
    ]
    for row in rows:
        date = str(row.get("Date") or "").replace("|", "\\|")
        decision = str(row.get("Decision") or "").replace("|", "\\|").replace("\n", " ")
        rationale = str(row.get("Rationale") or "").replace("|", "\\|").replace("\n", " ")
        if not decision:
            continue
        lines.append(f"| {date} | {decision} | {rationale} |")
    lines.append("")
    return "\n".join(lines)


def fact_identity(row: dict[str, Any], project: str) -> tuple[str, str]:
    return (
        str(row.get("Key") or "").strip(),
        str(row.get("Project") or project).strip(),
    )


def decision_identity(row: dict[str, Any], project: str) -> tuple[str, str, str]:
    return (
        str(row.get("Date") or "").strip(),
        str(row.get("Decision") or "").strip(),
        str(row.get("Project") or project).strip(),
    )


def parse_updated(value: str) -> datetime | None:
    text = (value or "").strip()
    if not text:
        return None
    text = text.replace("Z", "+00:00")
    # Noco often returns "2026-09-23 00:00:00+00:00"
    text = re.sub(r"(\d{4}-\d{2}-\d{2}) (\d)", r"\1T\2", text)
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"):
            try:
                return datetime.strptime(text[:19], fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
    return None


def where_project(project: str) -> str:
    safe = project.replace(")", "").replace("(", "")
    return f"(Project,eq,{safe})"


def filter_rows_by_project(rows: list[dict[str, Any]], project: str) -> list[dict[str, Any]]:
    return [r for r in rows if str(r.get("Project") or "").strip() == project]


def push_facts_for_scope(cfg: dict[str, Any], scope: str) -> int:
    client, facts_id, _ = require_client(cfg)
    path = path_for_scope(cfg, "facts", scope)
    project = project_for_scope(cfg, scope)
    if not path.is_file():
        print(f"No facts file at {path}")
        return 0
    local_rows = [
        {
            "Key": r["Key"],
            "Value": r["Value"],
            "Updated": r["Updated"]
            or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "Project": project,
            "Source": path.as_posix().replace("\\", "/"),
        }
        for r in parse_facts_md(path.read_text(encoding="utf-8"))
    ]
    if not local_rows:
        print(f"No fact rows to push ({scope})")
        return 0

    existing = filter_rows_by_project(client.list_records(facts_id), project)
    # Also catch null-project rows with same Key for this repo's first push
    if scope == "repo":
        for remote in client.list_records(facts_id):
            if str(remote.get("Project") or "").strip():
                continue
            key = str(remote.get("Key") or "").strip()
            if any(r["Key"] == key for r in local_rows) and remote not in existing:
                existing.append(remote)

    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    for remote in existing:
        key = fact_identity(remote, project)
        if key not in by_key:
            by_key[key] = remote
        # Also index null-project remotes under target project key
        null_key = (str(remote.get("Key") or "").strip(), project)
        if not str(remote.get("Project") or "").strip() and null_key not in by_key:
            by_key[null_key] = remote

    to_create: list[dict[str, Any]] = []
    to_update: list[dict[str, Any]] = []
    for row in local_rows:
        key = fact_identity(row, project)
        remote = by_key.get(key)
        if remote is None:
            to_create.append(row)
            continue
        rid = remote_record_id(remote)
        if rid is None:
            continue
        remote_val = str(remote.get("Value") or "")
        remote_proj = str(remote.get("Project") or "").strip()
        if remote_val != row["Value"] or remote_proj != project:
            to_update.append(
                {
                    "Id": rid,
                    "Key": row["Key"],
                    "Value": row["Value"],
                    "Updated": row["Updated"],
                    "Project": project,
                    "Source": row["Source"],
                }
            )

    if to_create:
        client.create_records(facts_id, to_create)
    if to_update:
        client.update_records(facts_id, to_update)
    print(
        f"Upserted facts ({scope}/{project}) -> {facts_id} "
        f"(created={len(to_create)} updated={len(to_update)} "
        f"unchanged={len(local_rows) - len(to_create) - len(to_update)})"
    )
    return 0


def push_decisions_for_scope(
    cfg: dict[str, Any],
    scope: str,
    *,
    conversation_id: str | None = None,
) -> int:
    client, _, decisions_id = require_client(cfg)
    path = path_for_scope(cfg, "decisions", scope)
    project = project_for_scope(cfg, scope)
    if not path.is_file():
        print(f"No decisions file at {path}")
        return 0
    conv = (conversation_id or "").strip()
    local_rows = [
        {
            "Date": r["Date"],
            "Decision": r["Decision"],
            "Rationale": r["Rationale"],
            "Project": project,
        }
        for r in parse_decisions_md(path.read_text(encoding="utf-8"))
    ]
    if not local_rows:
        print(f"No decision rows to push ({scope})")
        return 0

    existing = client.list_records(decisions_id)
    by_key: dict[tuple[str, str, str], dict[str, Any]] = {}
    by_content: dict[tuple[str, str], dict[str, Any]] = {}
    for remote in existing:
        key = decision_identity(remote, str(remote.get("Project") or project))
        if key not in by_key:
            by_key[key] = remote
        content_key = (str(remote.get("Date") or "").strip(), str(remote.get("Decision") or "").strip())
        if content_key not in by_content:
            by_content[content_key] = remote

    to_create: list[dict[str, Any]] = []
    to_update: list[dict[str, Any]] = []
    for row in local_rows:
        key = decision_identity(row, project)
        remote = by_key.get(key)
        if remote is None:
            # Prefer retargeting same Date+Decision from another Project (e.g. moved to overall)
            content_key = (row["Date"].strip(), row["Decision"].strip())
            remote = by_content.get(content_key)
        if remote is None:
            create_row = dict(row)
            if conv:
                create_row["ConversationId"] = conv
            to_create.append(create_row)
            continue
        rid = remote_record_id(remote)
        if rid is None:
            continue
        remote_rationale = str(remote.get("Rationale") or "")
        remote_project = str(remote.get("Project") or "").strip()
        remote_conv = str(remote.get("ConversationId") or "").strip()
        needs_content = remote_rationale != row["Rationale"] or remote_project != project
        # First-writer provenance: stamp ConversationId only when remote is blank.
        stamp_conv = bool(conv) and not remote_conv
        if needs_content or stamp_conv:
            update_row: dict[str, Any] = {
                "Id": rid,
                "Date": row["Date"],
                "Decision": row["Decision"],
                "Rationale": row["Rationale"],
                "Project": project,
            }
            if stamp_conv:
                update_row["ConversationId"] = conv
            to_update.append(update_row)

    if to_create:
        client.create_records(decisions_id, to_create)
    if to_update:
        client.update_records(decisions_id, to_update)
    print(
        f"Upserted decisions ({scope}/{project}) -> {decisions_id} "
        f"(created={len(to_create)} updated={len(to_update)} "
        f"unchanged={len(local_rows) - len(to_create) - len(to_update)})"
    )
    return 0


def push_now_for_scope(cfg: dict[str, Any], scope: str, *, source: str = "desktop") -> int:
    client, now_id = require_now_table(cfg)
    path = path_for_scope(cfg, "now", scope)
    project = project_for_scope(cfg, scope)
    if not path.is_file():
        print(f"No NOW file at {path}")
        return 0
    content = path.read_text(encoding="utf-8")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    existing = client.list_records(now_id)
    match = next(
        (row for row in existing if str(row.get("Project") or "").strip() == project),
        None,
    )
    payload = {
        "Project": project,
        "Content": content,
        "Updated": stamp,
        "Source": source,
    }
    if match is None:
        client.create_records(now_id, [payload])
        print(f"Created NOW snapshot ({scope}) -> {now_id} project={project}")
        return 0
    rid = remote_record_id(match)
    if rid is None:
        raise SystemExit("Remote NOW row missing Id")
    if str(match.get("Content") or "") == content:
        print(f"NOW snapshot unchanged ({scope}) -> {now_id} project={project}")
        return 0
    client.update_records(now_id, [{"Id": rid, **payload}])
    print(f"Updated NOW snapshot ({scope}) -> {now_id} project={project}")
    return 0


def cmd_push_facts(cfg: dict[str, Any], *, scope: str) -> int:
    code = 0
    for s in scopes_from_arg(scope):
        code = push_facts_for_scope(cfg, s) or code
    return code


def cmd_push_decisions(
    cfg: dict[str, Any],
    *,
    scope: str,
    conversation_id: str | None = None,
) -> int:
    code = 0
    for s in scopes_from_arg(scope):
        code = push_decisions_for_scope(cfg, s, conversation_id=conversation_id) or code
    return code


def cmd_push_now(cfg: dict[str, Any], *, source: str = "desktop", scope: str = "repo") -> int:
    code = 0
    for s in scopes_from_arg(scope):
        code = push_now_for_scope(cfg, s, source=source) or code
    return code


def cmd_push_all(
    cfg: dict[str, Any],
    *,
    source: str = "desktop",
    scope: str = "all",
    conversation_id: str | None = None,
) -> int:
    code = 0
    code = cmd_push_facts(cfg, scope=scope) or code
    code = cmd_push_decisions(cfg, scope=scope, conversation_id=conversation_id) or code
    code = cmd_push_now(cfg, source=source, scope=scope) or code
    return code


def cmd_pull_facts(cfg: dict[str, Any], *, scope: str) -> int:
    client, facts_id, _ = require_client(cfg)
    for s in scopes_from_arg(scope):
        project = project_for_scope(cfg, s)
        rows = filter_rows_by_project(client.list_records(facts_id), project)
        path = path_for_scope(cfg, "facts", s)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(facts_to_markdown(rows, overall=(s == "overall")), encoding="utf-8")
        print(f"Wrote {len(rows)} facts ({s}/{project}) -> {path}")
    return 0


def cmd_pull_now(cfg: dict[str, Any], *, scope: str = "repo") -> int:
    client, now_id = require_now_table(cfg)
    existing = client.list_records(now_id)
    code = 0
    for s in scopes_from_arg(scope):
        project = project_for_scope(cfg, s)
        match = next(
            (row for row in existing if str(row.get("Project") or "").strip() == project),
            None,
        )
        if match is None:
            print(f"No NOW snapshot in Noco for project={project}")
            code = 1
            continue
        content = str(match.get("Content") or "")
        if not content.strip():
            print(f"Remote NOW snapshot empty for project={project}")
            code = 1
            continue
        path = path_for_scope(cfg, "now", s)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        print(f"Wrote NOW snapshot ({s}) -> {path} (source={match.get('Source')})")
    return code


def merge_facts_local(path: Path, remote_rows: list[dict[str, Any]], *, overall: bool) -> tuple[int, int]:
    path.parent.mkdir(parents=True, exist_ok=True)
    local_text = path.read_text(encoding="utf-8") if path.is_file() else EMPTY_FACTS_HEADER
    local = {r["Key"]: r for r in parse_facts_md(local_text)}
    added = 0
    updated = 0
    for remote in remote_rows:
        key = str(remote.get("Key") or "").strip()
        if not key:
            continue
        value = str(remote.get("Value") or "")
        updated_s = str(remote.get("Updated") or "")
        if key not in local:
            local[key] = {"Key": key, "Value": value, "Updated": updated_s}
            added += 1
            continue
        remote_dt = parse_updated(updated_s)
        local_dt = parse_updated(local[key].get("Updated", ""))
        if remote_dt and (local_dt is None or remote_dt > local_dt) and local[key]["Value"] != value:
            local[key] = {"Key": key, "Value": value, "Updated": updated_s}
            updated += 1
        elif local[key]["Value"] != value and local_dt is None and remote_dt is None:
            # No timestamps: fill only if local empty
            if not local[key]["Value"].strip() and value.strip():
                local[key] = {"Key": key, "Value": value, "Updated": updated_s}
                updated += 1
    path.write_text(
        facts_to_markdown(list(local.values()), overall=overall),
        encoding="utf-8",
    )
    return added, updated


def merge_decisions_local(
    path: Path, remote_rows: list[dict[str, Any]], *, overall: bool
) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    local_text = path.read_text(encoding="utf-8") if path.is_file() else EMPTY_DECISIONS_HEADER
    local_list = parse_decisions_md(local_text)
    seen = {(r["Date"].strip(), r["Decision"].strip()) for r in local_list}
    added = 0
    for remote in remote_rows:
        date = str(remote.get("Date") or "").strip()
        decision = str(remote.get("Decision") or "").strip()
        if not decision:
            continue
        key = (date, decision)
        if key in seen:
            continue
        local_list.insert(
            0,
            {
                "Date": date,
                "Decision": decision,
                "Rationale": str(remote.get("Rationale") or ""),
            },
        )
        seen.add(key)
        added += 1
    path.write_text(decisions_to_markdown(local_list, overall=overall), encoding="utf-8")
    return added


def merge_now_local(path: Path, remote: dict[str, Any] | None) -> bool:
    if remote is None:
        return False
    content = str(remote.get("Content") or "")
    if not content.strip():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file() or not path.read_text(encoding="utf-8").strip():
        path.write_text(content, encoding="utf-8")
        return True
    local = path.read_text(encoding="utf-8")
    if local == content:
        return False
    remote_dt = parse_updated(str(remote.get("Updated") or ""))
    # Prefer remote when it has a stamp and differs (Cloud/other machine newer)
    if remote_dt is not None:
        path.write_text(content, encoding="utf-8")
        return True
    return False


def cmd_pull_diff(cfg: dict[str, Any], *, scope: str = "all") -> int:
    """Compare NocoDB to local md and fill missing/stale rows (post-compact path)."""
    client, facts_id, decisions_id = require_client(cfg)
    all_facts = client.list_records(facts_id)
    all_decisions = client.list_records(decisions_id)
    now_rows: list[dict[str, Any]] = []
    try:
        _, now_id = require_now_table(cfg)
        now_rows = client.list_records(now_id)
    except SystemExit:
        now_id = ""

    for s in scopes_from_arg(scope):
        project = project_for_scope(cfg, s)
        facts = filter_rows_by_project(all_facts, project)
        decisions = filter_rows_by_project(all_decisions, project)
        now_match = next(
            (r for r in now_rows if str(r.get("Project") or "").strip() == project),
            None,
        )
        fa, fu = merge_facts_local(
            path_for_scope(cfg, "facts", s), facts, overall=(s == "overall")
        )
        da = merge_decisions_local(
            path_for_scope(cfg, "decisions", s), decisions, overall=(s == "overall")
        )
        nu = merge_now_local(path_for_scope(cfg, "now", s), now_match) if now_id else False
        print(
            f"pull-diff {s}/{project}: facts +{fa}/~{fu}, decisions +{da}, now_updated={nu}"
        )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="NocoDB Agent Memory sync")
    parser.add_argument(
        "command",
        choices=(
            "check",
            "pull-facts",
            "push-facts",
            "push-decisions",
            "push-now",
            "pull-now",
            "push-all",
            "pull-diff",
        ),
        help="sync command",
    )
    parser.add_argument(
        "--source",
        default="desktop",
        help="Source label for push-now (desktop|cloud|manual)",
    )
    parser.add_argument(
        "--scope",
        default="all",
        choices=("repo", "overall", "all"),
        help="Which Project scope(s) to sync (default: all for push-all/pull-diff; "
        "push-decisions/push-now historically defaulted to repo — use --scope)",
    )
    parser.add_argument(
        "--conversation-id",
        default="",
        help="Stamp decisions.ConversationId on create (and blank-only update)",
    )
    args = parser.parse_args()
    cfg = load_cfg()

    # Preserve prior default for single-scope commands when callers omit intent:
    # afterFileEdit historically pushed repo only. Hooks pass --scope explicitly.
    scope = str(args.scope or "all")
    if args.command in ("push-decisions", "push-now", "pull-now") and scope == "all":
        # Default these to repo unless caller overrode — but argparse default is all.
        # Hooks will pass --scope. For CLI convenience: push-decisions without flag = all
        # after this upgrade (safer for overall). Keep as given.
        pass
    conversation_id = str(args.conversation_id or "").strip() or None

    if args.command == "check":
        return cmd_check(cfg)
    if args.command == "pull-facts":
        return cmd_pull_facts(cfg, scope=scope if scope != "all" else "all")
    if args.command == "push-facts":
        return cmd_push_facts(cfg, scope=scope)
    if args.command == "push-decisions":
        return cmd_push_decisions(cfg, scope=scope, conversation_id=conversation_id)
    if args.command == "push-now":
        return cmd_push_now(cfg, source=str(args.source or "desktop"), scope=scope)
    if args.command == "pull-now":
        return cmd_pull_now(cfg, scope=scope if scope != "all" else "repo")
    if args.command == "push-all":
        return cmd_push_all(
            cfg,
            source=str(args.source or "desktop"),
            scope=scope,
            conversation_id=conversation_id,
        )
    return cmd_pull_diff(cfg, scope=scope)


if __name__ == "__main__":
    raise SystemExit(main())
