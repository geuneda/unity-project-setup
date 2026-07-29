#!/usr/bin/env python3
"""Audit UI Toolkit source against mobile-game guardrails."""

from __future__ import annotations

import argparse
import fnmatch
import json
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


DEFAULTS = {
    "class_prefix": "mg-",
    "token_file_glob": "*Tokens.uss",
    "minimum_touch_target": 48,
    "minimum_font_size": 12,
    "maximum_selector_depth": 3,
    "require_safe_area_on_screens": True,
    "screen_file_glob": "*Screen.uxml",
}
IGNORED = {".git", "Library", "Logs", "Temp", "UserSettings", "obj"}
BLOCK = re.compile(r"([^{}]+)\{([^{}]*)\}", re.DOTALL)
PROPERTY = re.compile(r"([-\w]+)\s*:\s*([^;]+);")
COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)")
PIXELS = re.compile(r"^\s*(\d+(?:\.\d+)?)px\s*$")
VARIABLE = re.compile(r"^\s*var\(\s*(--[-\w]+)\s*\)\s*$")


@dataclass(frozen=True)
class Finding:
    severity: str
    code: str
    path: str
    line: int
    message: str


def files(root: Path, suffix: str) -> list[Path]:
    if root.is_file():
        return [root] if root.suffix.lower() == suffix else []
    return [
        path for path in root.rglob(f"*{suffix}")
        if not any(part in IGNORED for part in path.parts)
    ]


def line(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def px(value: str | None, variables: dict[str, str]) -> float | None:
    seen: set[str] = set()
    while value is not None:
        match = PIXELS.match(value)
        if match:
            return float(match.group(1))
        variable = VARIABLE.match(value)
        if not variable or variable.group(1) in seen:
            return None
        seen.add(variable.group(1))
        value = variables.get(variable.group(1))
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    config = dict(DEFAULTS)
    if args.config:
        config.update(json.loads(args.config.read_text(encoding="utf-8")))

    root = args.root.expanduser().resolve()
    uss_files = sorted(files(root, ".uss"))
    uxml_files = sorted(files(root, ".uxml"))
    findings: list[Finding] = []
    variables: dict[str, str] = {}
    rules: list[tuple[list[str], dict[str, str], Path, int]] = []
    combined_uss = ""

    for path in uss_files:
        text = path.read_text(encoding="utf-8")
        combined_uss += text
        if not fnmatch.fnmatch(path.name, config["token_file_glob"]):
            for match in COLOR.finditer(text):
                findings.append(Finding(
                    "error", "literal-color", path.name, line(text, match.start()),
                    "Use a semantic color token outside token files."))
        clean = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
        for match in BLOCK.finditer(clean):
            selectors = [part.strip() for part in match.group(1).split(",")]
            properties = dict(PROPERTY.findall(match.group(2)))
            variables.update({
                name: value.strip() for name, value in properties.items()
                if name.startswith("--")
            })
            depth = max(len(re.split(r"\s+|>", selector.strip())) for selector in selectors)
            if depth > int(config["maximum_selector_depth"]):
                findings.append(Finding(
                    "warning", "deep-selector", path.name, line(clean, match.start()),
                    f"Selector depth {depth} exceeds {config['maximum_selector_depth']}."))
            size = px(properties.get("font-size"), variables)
            if size is not None and size < float(config["minimum_font_size"]):
                findings.append(Finding(
                    "warning", "small-text", path.name, line(clean, match.start()),
                    f"Font size {size:g}px is below {config['minimum_font_size']}px."))
            rules.append((selectors, properties, path, line(clean, match.start())))

    if not uss_files and not uxml_files:
        findings.append(Finding("error", "no-ui-files", ".", 1, "No UXML or USS found."))

    for path in uxml_files:
        text = path.read_text(encoding="utf-8")
        try:
            tree = ET.fromstring(text)
        except ET.ParseError as error:
            findings.append(Finding(
                "error", "invalid-uxml", path.name, error.position[0], str(error)))
            continue

        if re.search(r"\sstyle\s*=", text, re.IGNORECASE):
            findings.append(Finding(
                "error", "inline-style", path.name, 1,
                "Move inline UXML styles into USS."))

        is_screen = fnmatch.fnmatch(path.name, config["screen_file_glob"])
        has_safe_area = any(
            element.attrib.get("name") == "safe-area"
            or f"{config['class_prefix']}safe-area" in element.attrib.get("class", "").split()
            for element in tree.iter()
        )
        if is_screen and config["require_safe_area_on_screens"] and not has_safe_area:
            findings.append(Finding(
                "error", "missing-safe-area", path.name, 1,
                "Screen needs a safe-area element."))

        for element in tree.iter():
            if element.tag.rsplit("}", 1)[-1] not in {"Button", "Toggle", "Slider"}:
                continue
            classes = element.attrib.get("class", "").split()
            relevant = [
                properties for selectors, properties, _, _ in rules
                if any(
                    re.search(rf"\.{re.escape(class_name)}(?![-\w])", selector)
                    for class_name in classes for selector in selectors
                )
            ]
            width = max(
                [value for properties in relevant
                 if (value := px(properties.get("min-width") or properties.get("width"), variables))
                 is not None],
                default=0,
            )
            height = max(
                [value for properties in relevant
                 if (value := px(properties.get("min-height") or properties.get("height"), variables))
                 is not None],
                default=0,
            )
            minimum = float(config["minimum_touch_target"])
            if width < minimum or height < minimum:
                findings.append(Finding(
                    "error", "small-touch-target", path.name, 1,
                    f"Interactive target needs at least {minimum:g}px width and height."))

    for selector in (".mg-button:active", ".mg-button:disabled"):
        if selector not in combined_uss:
            findings.append(Finding(
                "error", "missing-control-state", "USS", 1,
                f"Required selector is missing: {selector}"))

    errors = sum(item.severity == "error" for item in findings)
    warnings = sum(item.severity == "warning" for item in findings)
    score = max(0, 100 - errors * 12 - warnings * 3)
    if args.json:
        print(json.dumps({
            "score": score,
            "errors": errors,
            "warnings": warnings,
            "findings": [item.__dict__ for item in findings],
        }, indent=2))
    else:
        print(f"UI audit score: {score}/100 ({errors} errors, {warnings} warnings)")
        for item in findings:
            print(
                f"{item.severity.upper():7} {item.code:24} "
                f"{item.path}:{item.line} {item.message}")

    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    sys.exit(main())
