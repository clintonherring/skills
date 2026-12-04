#!/usr/bin/env python3
"""One-off: classify local memory into repo vs overall for kit-installed repos."""

from __future__ import annotations

import re
from pathlib import Path

ROOTS = [
    Path(r"c:\Users\clinton\Documents\monitoring"),
    Path(r"c:\Users\clinton\Documents\mygithub\opensarcompanion"),
    Path(r"c:\Users\clinton\Documents\mygithub\pocketatc"),
    Path(r"c:\Users\clinton\Documents\mygithub\infrastructure"),
    Path(r"c:\Users\clinton\Documents\mygithub\apex"),
    Path(r"c:\Users\clinton\Documents\mygithub\agentic-dev-bootstrap-android"),
    Path(r"c:\Users\clinton\Documents\mygithub\skills"),
]


def parse_table(path: Path) -> list[list[str]]:
    if not path.is_file():
        return []
    rows: list[list[str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if not cells:
            continue
        if cells[0].lower() in ("date", "key") or set(cells[0]) <= {"-", ":"}:
            continue
        rows.append(cells)
    return rows


def write_decisions(path: Path, rows: list[list[str]], *, overall: bool) -> None:
    title = "# Recent decisions (overall)" if overall else "# Recent decisions"
    note = (
        "<!-- Newest first. Cross-repo choices. -->"
        if overall
        else "<!-- Newest first. -->"
    )
    lines = [title, "", note, "", "| Date | Decision | Rationale |", "| --- | --- | --- |"]
    for r in rows:
        while len(r) < 3:
            r.append("")
        lines.append(f"| {r[0]} | {r[1]} | {r[2]} |")
    lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def write_facts(path: Path, rows: list[list[str]], *, overall: bool) -> None:
    title = "# Durable facts (overall)" if overall else "# Durable facts"
    note = "<!-- Cross-repo truths. -->" if overall else "<!-- Repo facts. -->"
    lines = [title, "", note, "", "| Key | Value | Updated |", "| --- | --- | --- |"]
    for r in rows:
        while len(r) < 3:
            r.append("")
        lines.append(f"| {r[0]} | {r[1]} | {r[2]} |")
    lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def merge_unique_decisions(
    primary: list[list[str]], extra: list[list[str]]
) -> list[list[str]]:
    seen = {(r[0], r[1]) for r in primary if len(r) >= 2}
    out = list(primary)
    for r in extra:
        if len(r) < 2:
            continue
        key = (r[0], r[1])
        if key not in seen:
            out.append(r)
            seen.add(key)
    return out


def merge_unique_facts(primary: list[list[str]], extra: list[list[str]]) -> list[list[str]]:
    seen = {r[0] for r in primary if r}
    out = list(primary)
    for r in extra:
        if not r or r[0] in seen:
            continue
        out.append(r)
        seen.add(r[0])
    return out


def classify_monitoring(root: Path) -> None:
    drows = parse_table(root / "memory" / "decisions.md")
    frows = parse_table(root / "memory" / "facts.md")
    overall_re = re.compile(
        r"opensar|notam|flight.?area|ED-318|ED-269|GoDrone|LVNL|companion|pocketatc|"
        r"cloud_sample|MinIO|autorouter|Natura|drone.?nfz|heliport|CTR|GeoLibre",
        re.I,
    )
    mon_re = re.compile(
        r"Loki|NPM|Alloy|UFM|GeoIP|max_query_series|Blackbox|grafana/alloy|DB-IP|"
        r"ufm-alloy|monitoring VPS|opensarmonitoring",
        re.I,
    )
    dec_repo: list[list[str]] = []
    dec_over: list[list[str]] = []
    for r in drows:
        text = " ".join(r)
        if overall_re.search(text) and not (
            mon_re.search(text) and not overall_re.search(text)
        ):
            if overall_re.search(text):
                # If also pure monitoring without opensar markers, keep repo
                if mon_re.search(text) and not re.search(
                    r"opensar|notam|flight.?area|ED-318|GoDrone|companion|pocketatc|"
                    r"cloud_sample|GeoLibre",
                    text,
                    re.I,
                ):
                    dec_repo.append(r)
                else:
                    dec_over.append(r)
            else:
                dec_repo.append(r)
        else:
            dec_repo.append(r)

    fact_overall_keys = {
        "nl_drone_nfz_source",
        "nl_ed318_shape",
        "lvnl_arcgis_status",
        "opensar_notam_source_status",
        "opensar_notaminbox",
        "opensar_notam_adhoc_import",
        "opensar_notam_table_access",
        "faa_notam_access_2026-11",
        "opensar_flight_area_storage",
        "opensar_flight_area_one_run",
        "opensar_backend_tests",
        "flight_area_apps_holes",
        "nl_ctr_zones_2026-11-26",
        "opensar_drone_nfz_stale",
        "opensar_drone_nfz_expected",
        "opensar_godrone_colours",
        "geolibre_selfhost",
        "opensar_map_stack",
        "working_rules",
        "memory_overall_project",
    }
    fact_repo = [r for r in frows if r and r[0] not in fact_overall_keys]
    fact_over = [r for r in frows if r and r[0] in fact_overall_keys]

    dec_over = merge_unique_decisions(
        dec_over, parse_table(root / "memory" / "overall" / "decisions.md")
    )
    fact_over = merge_unique_facts(
        fact_over, parse_table(root / "memory" / "overall" / "facts.md")
    )
    write_decisions(root / "memory" / "decisions.md", dec_repo, overall=False)
    write_decisions(root / "memory" / "overall" / "decisions.md", dec_over, overall=True)
    write_facts(root / "memory" / "facts.md", fact_repo, overall=False)
    write_facts(root / "memory" / "overall" / "facts.md", fact_over, overall=True)
    print(
        f"monitoring: decisions repo={len(dec_repo)} overall={len(dec_over)}; "
        f"facts repo={len(fact_repo)} overall={len(fact_over)}"
    )


def classify_generic(root: Path, name: str) -> None:
    dpath = root / "memory" / "decisions.md"
    fpath = root / "memory" / "facts.md"
    if not dpath.is_file():
        print(f"{name}: no decisions.md")
        return
    drows = parse_table(dpath)
    frows = parse_table(fpath)
    cross = re.compile(
        r"overall|all repos|cross-repo|Global ECC|Ultra default|Auto \(Cost\)|"
        r"NocoDB Agent Memory DB|never install or keep the older|"
        r"agent-memory only for NocoDB|Memory scope: clear repo|"
        r"After compaction: pull NocoDB|Local Cursor uses Python hooks",
        re.I,
    )
    d_repo = [r for r in drows if not cross.search(" ".join(r))]
    d_over = [r for r in drows if cross.search(" ".join(r))]
    f_repo = [
        r
        for r in frows
        if r
        and r[0] not in ("working_rules", "memory_overall_project")
        and not cross.search(" ".join(r))
    ]
    f_over = [
        r
        for r in frows
        if r
        and (
            r[0] in ("working_rules", "memory_overall_project")
            or cross.search(" ".join(r))
        )
    ]
    d_over = merge_unique_decisions(
        d_over, parse_table(root / "memory" / "overall" / "decisions.md")
    )
    f_over = merge_unique_facts(
        f_over, parse_table(root / "memory" / "overall" / "facts.md")
    )
    write_decisions(dpath, d_repo, overall=False)
    write_decisions(root / "memory" / "overall" / "decisions.md", d_over, overall=True)
    write_facts(fpath, f_repo, overall=False)
    write_facts(root / "memory" / "overall" / "facts.md", f_over, overall=True)
    print(
        f"{name}: decisions repo={len(d_repo)} overall={len(d_over)}; "
        f"facts repo={len(f_repo)} overall={len(f_over)}"
    )


def main() -> int:
    for root in ROOTS:
        if not (root / "memory.config.json").is_file():
            print(f"skip {root}")
            continue
        if root.name == "monitoring":
            classify_monitoring(root)
        elif root.name == "skills":
            # Already hand-classified; only ensure overall seed merged
            classify_generic(root, "skills")
        else:
            classify_generic(root, root.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
