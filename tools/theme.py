#!/usr/bin/env python3
"""Validate and package the ADArkMode Chrome theme using only the stdlib."""

from __future__ import annotations

import argparse
import json
import math
import re
import struct
import sys
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "manifest.json"
DIST_DIR = ROOT / "dist"
PROMO_PATH = ROOT / "store-assets" / "promo-440x280.png"
SCREENSHOT_PATH = ROOT / "store-assets" / "screenshot-1280x800.png"

SUPPORTED_COLOR_KEYS = {
    "background_tab",
    "background_tab_inactive",
    "background_tab_incognito",
    "background_tab_incognito_inactive",
    "bookmark_text",
    "button_background",
    "frame",
    "frame_inactive",
    "frame_incognito",
    "frame_incognito_inactive",
    "ntp_background",
    "ntp_header",
    "ntp_link",
    "ntp_text",
    "omnibox_background",
    "omnibox_text",
    "tab_background_text",
    "tab_background_text_inactive",
    "tab_background_text_incognito",
    "tab_background_text_incognito_inactive",
    "tab_text",
    "toolbar",
    "toolbar_button_icon",
    "toolbar_text",
}

FORBIDDEN_MANIFEST_KEYS = {
    "action",
    "background",
    "content_scripts",
    "externally_connectable",
    "host_permissions",
    "optional_host_permissions",
    "optional_permissions",
    "permissions",
    "update_url",
}


class ValidationError(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValidationError(message)


def load_manifest() -> dict:
    try:
        with MANIFEST_PATH.open(encoding="utf-8") as source:
            manifest = json.load(source)
    except (OSError, json.JSONDecodeError) as error:
        raise ValidationError(f"Cannot read strict JSON manifest: {error}") from error
    require(isinstance(manifest, dict), "Manifest root must be an object")
    return manifest


def png_dimensions(path: Path) -> tuple[int, int]:
    try:
        with path.open("rb") as image:
            header = image.read(24)
    except OSError as error:
        raise ValidationError(f"Cannot read {path.relative_to(ROOT)}: {error}") from error
    require(header[:8] == b"\x89PNG\r\n\x1a\n", f"{path} is not a PNG")
    require(header[12:16] == b"IHDR", f"{path} has no PNG IHDR header")
    return struct.unpack(">II", header[16:24])


def channel_luminance(channel: int) -> float:
    value = channel / 255
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def luminance(rgb: list[int]) -> float:
    red, green, blue = (channel_luminance(channel) for channel in rgb)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(first: list[int], second: list[int]) -> float:
    light, dark = sorted((luminance(first), luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def validate_manifest(manifest: dict) -> list[str]:
    require(manifest.get("manifest_version") == 3, "manifest_version must be 3")
    require(isinstance(manifest.get("name"), str), "name must be a string")
    require(0 < len(manifest["name"]) <= 75, "name must contain 1-75 characters")
    require(
        isinstance(manifest.get("description"), str)
        and 0 < len(manifest["description"]) <= 132,
        "description must contain 1-132 characters",
    )
    version = manifest.get("version")
    require(
        isinstance(version, str) and re.fullmatch(r"\d+(?:\.\d+){0,3}", version) is not None,
        "version must contain 1-4 dot-separated integers",
    )

    forbidden = sorted(FORBIDDEN_MANIFEST_KEYS.intersection(manifest))
    require(not forbidden, f"Executable, network, or permission keys are forbidden: {forbidden}")

    icons = manifest.get("icons")
    require(isinstance(icons, dict), "icons must be an object")
    icon_path = icons.get("128")
    require(isinstance(icon_path, str), "A 128px icon is required")
    icon_file = ROOT / icon_path
    require(icon_file.is_file(), f"Missing icon: {icon_path}")
    require(png_dimensions(icon_file) == (128, 128), "The package icon must be 128x128")

    theme = manifest.get("theme")
    require(isinstance(theme, dict), "theme must be an object")
    require(set(theme) == {"colors"}, "The shipped theme should contain only color settings")
    colors = theme.get("colors")
    require(isinstance(colors, dict) and colors, "theme.colors must be a non-empty object")

    unsupported = sorted(set(colors) - SUPPORTED_COLOR_KEYS)
    require(not unsupported, f"Unsupported Chrome theme color keys: {unsupported}")
    for name, value in colors.items():
        require(
            isinstance(value, list)
            and len(value) == 3
            and all(isinstance(channel, int) and not isinstance(channel, bool) and 0 <= channel <= 255 for channel in value),
            f"{name} must be an RGB array of three integers from 0 to 255",
        )

    contrast_pairs = {
        "active tab text / active surface": ("tab_text", "toolbar"),
        "inactive tab text / frame": ("tab_background_text", "frame"),
        "toolbar text / toolbar": ("toolbar_text", "toolbar"),
        "toolbar icons / toolbar": ("toolbar_button_icon", "toolbar"),
        "omnibox text / omnibox": ("omnibox_text", "omnibox_background"),
        "new tab text / new tab background": ("ntp_text", "ntp_background"),
    }
    reports = []
    for label, (foreground, background) in contrast_pairs.items():
        require(foreground in colors and background in colors, f"Missing colors for {label}")
        ratio = contrast_ratio(colors[foreground], colors[background])
        require(ratio >= 4.5, f"Insufficient contrast for {label}: {ratio:.2f}:1")
        reports.append(f"{label}: {ratio:.2f}:1")

    require(PROMO_PATH.is_file(), "Missing 440x280 promotional PNG")
    require(png_dimensions(PROMO_PATH) == (440, 280), "Promotional image must be 440x280")
    reports.append("promotional image: 440x280")
    if SCREENSHOT_PATH.exists():
        require(png_dimensions(SCREENSHOT_PATH) == (1280, 800), "Store screenshot must be 1280x800")
        reports.append("store screenshot: 1280x800")
    else:
        reports.append("store screenshot: pending user capture (see store-assets/SCREENSHOT.md)")
    return reports


def package_files(manifest: dict) -> list[Path]:
    files = [MANIFEST_PATH]
    for relative_path in manifest["icons"].values():
        candidate = ROOT / relative_path
        if candidate not in files:
            files.append(candidate)
    return files


def create_package(manifest: dict) -> Path:
    DIST_DIR.mkdir(exist_ok=True)
    package_path = DIST_DIR / f"adarkmode-{manifest['version']}.zip"
    if package_path.exists():
        package_path.unlink()
    files = package_files(manifest)
    with zipfile.ZipFile(package_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, path.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(package_path) as archive:
        names = archive.namelist()
        expected = [path.relative_to(ROOT).as_posix() for path in files]
        require(names == expected, f"Unexpected package contents: {names}")
        require(names[0] == "manifest.json", "manifest.json must be at the ZIP root")
        archive.testzip()
    return package_path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "package"))
    arguments = parser.parse_args()
    try:
        manifest = load_manifest()
        reports = validate_manifest(manifest)
        print("Theme manifest and assets are valid.")
        for report in reports:
            print(f"  {report}")
        if arguments.command == "package":
            package_path = create_package(manifest)
            print(f"Created {package_path.relative_to(ROOT)}")
    except ValidationError as error:
        print(f"Validation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
