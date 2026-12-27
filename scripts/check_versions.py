#!/usr/bin/env python3
"""Report Python and Django lifecycle updates not covered by Dependabot."""

import argparse
import datetime as dt
import json
import re
import sys
import urllib.request
from pathlib import Path

URLS = {
    "python": "https://endoflife.date/api/python.json",
    "django": "https://endoflife.date/api/django.json",
}


class CheckError(Exception):
    pass


def fetch(name: str, data_dir: Path | None) -> list[dict]:
    try:
        if data_dir is not None:
            raw = (data_dir / f"{name}.json").read_bytes()
        else:
            with urllib.request.urlopen(URLS[name], timeout=20) as response:
                raw = response.read()
        data = json.loads(raw)
    except Exception as exc:
        raise CheckError(f"{name}.json を取得または読み込みできません: {exc}") from exc
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise CheckError(f"{name}.json の形式が正しくありません")
    return data


def version(value: str, label: str) -> tuple[int, ...]:
    if not re.fullmatch(r"\d+(?:\.\d+)+", value):
        raise CheckError(f"{label} の版を読めません: {value!r}")
    return tuple(map(int, value.split(".")))


def cycle_version(value: object, label: str) -> tuple[int, ...]:
    if not isinstance(value, str):
        raise CheckError(f"{label} の cycle が不正です")
    return version(value, f"{label} cycle")


def is_lts(value: object, today: dt.date, label: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        try:
            return today > dt.date.fromisoformat(value)
        except ValueError as exc:
            raise CheckError(f"{label} の lts 日付が不正です: {value}") from exc
    raise CheckError(f"{label} の lts が不正です")


def support_ending_soon(entry: dict, today: dt.date, label: str) -> bool:
    eol = entry.get("eol")
    if eol is False:
        return False
    if eol is True:
        return True
    if not isinstance(eol, str):
        raise CheckError(f"{label} の eol が不正です")
    try:
        return (dt.date.fromisoformat(eol) - today).days <= 365
    except ValueError as exc:
        raise CheckError(f"{label} の eol 日付が不正です: {eol}") from exc


def run(root: Path, today: dt.date, data_dir: Path | None) -> str:
    try:
        py_text = (root / ".python-version").read_text().strip()
        django_text = (root / "requirements.txt").read_text()
    except OSError as exc:
        raise CheckError(f"版のファイルを読めません: {exc}") from exc
    py_match = re.fullmatch(r"\d+\.\d+\.\d+", py_text)
    django_match = re.search(r"^Django==([^\s]+)\s*$", django_text, re.MULTILINE | re.IGNORECASE)
    if not py_match:
        raise CheckError(".python-version の Python 版を読めません")
    if not django_match:
        raise CheckError("requirements.txt の Django 版を読めません")
    py_ver = version(py_text, ".python-version")
    django_ver = version(django_match.group(1), "requirements.txt")
    py_data = fetch("python", data_dir)
    django_data = fetch("django", data_dir)
    py_cycle = py_ver[:2]
    django_cycle = django_ver[:2]
    py_entry = next((item for item in py_data if cycle_version(item.get("cycle"), "Python") == py_cycle), None)
    django_entry = next((item for item in django_data if cycle_version(item.get("cycle"), "Django") == django_cycle), None)
    if py_entry is None:
        raise CheckError(f"Python {py_cycle[0]}.{py_cycle[1]} 系列が一覧にありません")
    if django_entry is None:
        raise CheckError(f"Django {django_cycle[0]}.{django_cycle[1]} 系列が一覧にありません")

    lines = []
    latest = py_entry.get("latest")
    if not isinstance(latest, str):
        raise CheckError("Python latest の版を読めません")
    latest_ver = version(latest, "Python latest")
    if latest_ver[:2] == py_cycle and latest_ver > py_ver:
        lines.append(f"- Python: `{'.'.join(map(str, py_ver))}` から `{latest}` へ更新（`.python-version`）。")

    for label, current, entry, file_name in (
        ("Python", py_ver, py_entry, ".python-version"),
        ("Django", django_ver, django_entry, "requirements.txt"),
    ):
        if support_ending_soon(entry, today, label):
            eol = entry.get("eol")
            when = "サポート終了済み" if eol is True or (isinstance(eol, str) and dt.date.fromisoformat(eol) < today) else f"サポート終了日 `{eol}`"
            lines.append(f"- {label} `{'.'.join(map(str, current))}`: {when}（`{file_name}` を確認）。")

    if any(line.startswith("- Python") for line in lines):
        lines.append("- Python の系列 (3.12 など) を変える場合は、`ci.yml`、`ruff.toml`、`README.md`、`CLAUDE.md` と `develop` の必須チェック名も更新してください。")

    later_lts = []
    for item in django_data:
        item_cycle = cycle_version(item.get("cycle"), "Django")
        if item_cycle > django_cycle and is_lts(item.get("lts"), today, "Django"):
            later_lts.append((item_cycle, item))
    if later_lts:
        later_cycle, item = min(later_lts, key=lambda pair: pair[0])
        latest_lts = item.get("latest")
        if not isinstance(latest_lts, str):
            raise CheckError("Django LTS latest の版を読めません")
        version(latest_lts, "Django LTS latest")
        lines.append(f"- Django: 現在の `{'.'.join(map(str, django_ver))}` から新しい LTS 系列 `{'.'.join(map(str, later_cycle))}`（`{latest_lts}`）を確認（`requirements.txt`）。")
    if not lines:
        return ""
    return "## Python / Django の更新確認\n\n" + "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--today", type=dt.date.fromisoformat)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        body = run(args.root, args.today or dt.datetime.now(dt.timezone.utc).date(), args.data_dir)
    except (CheckError, OSError, ValueError) as exc:
        print(f"check_versions: {exc}", file=sys.stderr)
        return 1
    if body:
        sys.stdout.write(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
