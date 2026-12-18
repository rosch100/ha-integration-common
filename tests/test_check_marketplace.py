"""Tests of scripts/check-marketplace.sh: Marketplace/HACS readiness for consumers."""

from __future__ import annotations

import json
import struct
import subprocess
import zlib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "check-marketplace.sh"
DOMAIN = "example"


def _png(width: int, height: int) -> bytes:
    """Build a minimal RGB PNG of the given size."""

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw = b"".join(b"\x00" + (b"\x00\x00\x00" * width) for _ in range(height))
    return b"".join(
        [
            b"\x89PNG\r\n\x1a\n",
            chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)),
            chunk(b"IDAT", zlib.compress(raw, 9)),
            chunk(b"IEND", b""),
        ]
    )


def _marketplace_consumer(root: Path) -> Path:
    """Create a consumer that passes the Marketplace readiness check."""
    integration = root / f"custom_components/{DOMAIN}"
    brand = integration / "brand"
    brand.mkdir(parents=True)
    (brand / "icon.png").write_bytes(_png(256, 256))
    (brand / "icon@2x.png").write_bytes(_png(512, 512))
    (integration / "manifest.json").write_text(
        json.dumps(
            {
                "domain": DOMAIN,
                "name": "Example",
                "version": "1.0.0",
                "documentation": "https://example.invalid",
                "issue_tracker": "https://example.invalid/issues",
                "codeowners": ["@example"],
                "config_flow": True,
                "iot_class": "local_polling",
                "categories": ["energy.backup_power"],
                "connectivity": ["network"],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (integration / "__init__.py").write_text(
        "from homeassistant.helpers import config_validation as cv\n"
        f'DOMAIN = "{DOMAIN}"\n'
        "CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)\n"
        "\n"
        "async def async_setup(hass, config):\n"
        "    return True\n",
        encoding="utf-8",
    )
    (root / "hacs.json").write_text(
        json.dumps({"name": "Example", "homeassistant": "2026.11.0"}) + "\n",
        encoding="utf-8",
    )
    return root


@pytest.fixture
def consumer(tmp_path: Path) -> Path:
    return _marketplace_consumer(tmp_path / "consumer")


def _run(consumer: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(SCRIPT), *args],
        cwd=consumer,
        capture_output=True,
        text=True,
        check=False,
    )


def test_matching_consumer_passes(consumer: Path) -> None:
    result = _run(consumer, DOMAIN)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "Marketplace-Check bestanden" in result.stdout


def test_missing_categories_fails(consumer: Path) -> None:
    manifest = consumer / f"custom_components/{DOMAIN}/manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    del data["categories"]
    manifest.write_text(json.dumps(data) + "\n", encoding="utf-8")

    result = _run(consumer, DOMAIN)

    assert result.returncode == 1
    assert "categories" in result.stdout


def test_unknown_category_fails(consumer: Path) -> None:
    manifest = consumer / f"custom_components/{DOMAIN}/manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["categories"] = ["not_a_real_category"]
    manifest.write_text(json.dumps(data) + "\n", encoding="utf-8")

    result = _run(consumer, DOMAIN)

    assert result.returncode == 1
    assert "unbekannte category" in result.stdout


def test_unknown_connectivity_fails(consumer: Path) -> None:
    manifest = consumer / f"custom_components/{DOMAIN}/manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["connectivity"] = ["wifi"]
    manifest.write_text(json.dumps(data) + "\n", encoding="utf-8")

    result = _run(consumer, DOMAIN)

    assert result.returncode == 1
    assert "unbekannte connectivity" in result.stdout


def test_wrong_icon_size_fails(consumer: Path) -> None:
    icon = consumer / f"custom_components/{DOMAIN}/brand/icon.png"
    icon.write_bytes(_png(128, 128))

    result = _run(consumer, DOMAIN)

    assert result.returncode == 1
    assert "muss 256x256 PNG sein" in result.stdout


def test_missing_config_schema_fails(consumer: Path) -> None:
    init_py = consumer / f"custom_components/{DOMAIN}/__init__.py"
    init_py.write_text(
        "async def async_setup(hass, config):\n    return True\n",
        encoding="utf-8",
    )

    result = _run(consumer, DOMAIN)

    assert result.returncode == 1
    assert "CONFIG_SCHEMA" in result.stdout


def test_missing_hacs_json_fails(consumer: Path) -> None:
    (consumer / "hacs.json").unlink()

    result = _run(consumer, DOMAIN)

    assert result.returncode == 1
    assert "hacs.json fehlt" in result.stdout


def test_domain_argument_is_required(consumer: Path) -> None:
    result = _run(consumer)

    assert result.returncode != 0
    assert "usage: check-marketplace.sh" in result.stderr
