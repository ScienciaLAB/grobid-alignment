"""Recursive TEI -> lossy JSON batch converter.

This script walks an input directory (including subdirectories), converts any TEI/XML
files it finds into a JSON representation, and writes the outputs into an output
root while preserving the relative folder structure.

The actual transformation is delegated to:
    TEI2LossyJSONConverter.convert_tei_file

Example:
  input_dir/
    a/one.tei.xml
    b/two.xml

  output_dir/
    a/one.json
    b/two.json

"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from grobid_client.format.TEI2LossyJSON import convert_tei_file


def _is_tei_like(path: Path, extensions: set[str]) -> bool:
    if not path.is_file():
        return False
    name = path.name.lower()
    if name.endswith(".tei.xml"):
        return True
    return path.suffix.lower() in extensions


def _output_path_for(input_file: Path, *, relative_to: Path, output_root: Path) -> Path:
    """Map an input file to an output json path, preserving relative structure."""

    rel = input_file.relative_to(relative_to)

    # Handle '.tei.xml' specifically (common for TEI exports)
    name_lower = input_file.name.lower()
    if name_lower.endswith(".tei.xml"):
        out_name = input_file.name[: -len(".tei.xml")] + ".json"
    else:
        out_name = input_file.stem + ".json"

    out_name = out_name.replace(".grobid.json", ".json")  # just in case

    return output_root / rel.parent / out_name


def _iter_input_files(input_path: Path, *, extensions: set[str]) -> Iterable[Path]:
    if input_path.is_file():
        if _is_tei_like(input_path, extensions):
            yield input_path
        return

    for root, _dirs, files in os.walk(input_path):
        root_path = Path(root)
        for file_name in files:
            p = root_path / file_name
            if _is_tei_like(p, extensions):
                yield p


# --- processing -------------------------------------------------------------


@dataclass
class Stats:
    discovered: int = 0
    converted: int = 0
    skipped: int = 0
    failed: int = 0


def convert_tree(
    *,
    input_path: Path,
    output_dir: Path,
    overwrite: bool,
    fail_fast: bool,
    relative_to: Path,
    extensions: set[str],
    dry_run: bool,
) -> Stats:
    stats = Stats()

    for tei_file in sorted(_iter_input_files(input_path, extensions=extensions)):
        stats.discovered += 1

        out_path = _output_path_for(
            tei_file, relative_to=relative_to, output_root=output_dir
        )

        if out_path.exists() and not overwrite:
            stats.skipped += 1
            continue

        if dry_run:
            print(f"DRY-RUN: {tei_file} -> {out_path}")
            stats.converted += 1
            continue

        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)

            # The converter is responsible for reading the TEI content and producing
            # JSON output. We pass in both paths, because that's the most common
            # signature for file-based converters.
            converted_json = convert_tei_file(tei_file, stream=False)
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(converted_json, f, ensure_ascii=False, indent=2)

            stats.converted += 1
        except Exception as exc:
            stats.failed += 1
            print(f"ERROR converting {tei_file}: {exc}", file=sys.stderr)
            if fail_fast:
                raise

    return stats


# --- CLI --------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Recursively convert TEI/XML files to lossy JSON",
    )
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="Input TEI file or directory containing TEI/XML files (recursively)",
    )
    parser.add_argument(
        "--output",
        "-o",
        required=True,
        help="Output directory (mirrors input structure)",
    )
    parser.add_argument(
        "--relative-to",
        default=None,
        help=(
            "Base directory used to compute output relative paths. "
            "Defaults to the input directory (or the input file's parent)."
        ),
    )
    parser.add_argument(
        "--extensions",
        default=".xml,.tei",
        help=(
            "Comma-separated list of file extensions to consider. "
            "'.tei.xml' is always included. Default: '.xml,.tei'"
        ),
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing JSON outputs",
    )
    parser.add_argument(
        "--fail-fast",
        action="store_true",
        help="Stop at first conversion error",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned conversions without writing outputs",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    input_path = Path(args.input).expanduser().resolve()
    output_dir = Path(args.output).expanduser().resolve()

    if not input_path.exists():
        print(f"Input path does not exist: {input_path}", file=sys.stderr)
        return 2

    relative_to = (
        Path(args.relative_to).expanduser().resolve() if args.relative_to else None
    )
    if relative_to is None:
        relative_to = input_path if input_path.is_dir() else input_path.parent

    # Normalize extensions
    extensions = {
        (
            ext.strip().lower()
            if ext.strip().startswith(".")
            else f".{ext.strip().lower()}"
        )
        for ext in str(args.extensions).split(",")
        if ext.strip()
    }

    output_dir.mkdir(parents=True, exist_ok=True)

    stats = convert_tree(
        input_path=input_path,
        output_dir=output_dir,
        overwrite=bool(args.overwrite),
        fail_fast=bool(args.fail_fast),
        relative_to=relative_to,
        extensions=extensions,
        dry_run=bool(args.dry_run),
    )

    print(
        "Summary: "
        f"discovered={stats.discovered}, converted={stats.converted}, "
        f"skipped={stats.skipped}, failed={stats.failed}"
    )

    return 1 if stats.failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
