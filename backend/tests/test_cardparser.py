"""Tests for the character card file parser."""

import base64
import json
import struct
import zlib

import pytest
from rpbot.cardparser import extract_card_json, read_character_file, read_png_text_chunks

# ---------------------------------------------------------------------------
# Helpers — minimal PNG construction
# ---------------------------------------------------------------------------

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _make_png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    """Build a single PNG chunk (length + type + data + CRC)."""
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def _make_ihdr() -> bytes:
    """Minimal 1x1 RGB IHDR chunk."""
    # Width=1, Height=1, BitDepth=8, ColorType=2(RGB), Compression=0, Filter=0, Interlace=0
    data = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    return _make_png_chunk(b"IHDR", data)


def _make_text_chunk(keyword: str, text: str) -> bytes:
    """Build a PNG tEXt chunk."""
    data = keyword.encode("latin-1") + b"\x00" + text.encode("latin-1")
    return _make_png_chunk(b"tEXt", data)


def _make_iend() -> bytes:
    """Build a PNG IEND chunk."""
    return _make_png_chunk(b"IEND", b"")


def _make_character_png(card_dict: dict, chunk_keyword: str = "chara") -> bytes:
    """Build a minimal valid PNG with an embedded character card."""
    card_json = json.dumps(card_dict).encode("utf-8")
    card_b64 = base64.b64encode(card_json).decode("ascii")
    return _PNG_SIGNATURE + _make_ihdr() + _make_text_chunk(chunk_keyword, card_b64) + _make_iend()


# ---------------------------------------------------------------------------
# Sample card data
# ---------------------------------------------------------------------------

SAMPLE_CARD_V2 = {
    "spec": "chara_card_v2",
    "spec_version": "2.0",
    "data": {
        "name": "Luna",
        "description": "An elven seer.",
        "personality": "Wise and cryptic.",
        "scenario": "Under the moonlit canopy.",
        "first_mes": "Welcome, traveler.",
        "mes_example": "<START>\n{{user}}: Hello\n{{char}}: Greetings.",
        "creator_notes": "",
        "system_prompt": "",
        "post_history_instructions": "",
        "alternate_greetings": [],
        "tags": ["fantasy", "elf"],
        "creator": "test-user",
        "character_version": "1.0",
        "extensions": {},
    },
}


# ---------------------------------------------------------------------------
# Tests — PNG chunk reading
# ---------------------------------------------------------------------------


class TestReadPngTextChunks:
    """Tests for read_png_text_chunks()."""

    def test_reads_chara_chunk(self, tmp_path):
        """Should extract tEXt chunks from a valid PNG."""
        png = _make_character_png(SAMPLE_CARD_V2)
        path = tmp_path / "test.png"
        path.write_bytes(png)

        chunks = read_png_text_chunks(path)

        assert "chara" in chunks
        # Verify the base64 decodes to valid JSON
        decoded = json.loads(base64.b64decode(chunks["chara"]))
        assert decoded["data"]["name"] == "Luna"

    def test_reads_ccv3_chunk(self, tmp_path):
        """Should extract a ccv3 tEXt chunk."""
        png = _make_character_png(SAMPLE_CARD_V2, chunk_keyword="ccv3")
        path = tmp_path / "test.png"
        path.write_bytes(png)

        chunks = read_png_text_chunks(path)

        assert "ccv3" in chunks
        assert "chara" not in chunks

    def test_reads_multiple_text_chunks(self, tmp_path):
        """Should extract all tEXt chunks from a PNG."""
        card_b64 = base64.b64encode(json.dumps(SAMPLE_CARD_V2).encode()).decode()
        png = (
            _PNG_SIGNATURE
            + _make_ihdr()
            + _make_text_chunk("chara", card_b64)
            + _make_text_chunk("ccv3", card_b64)
            + _make_iend()
        )
        path = tmp_path / "test.png"
        path.write_bytes(png)

        chunks = read_png_text_chunks(path)

        assert "chara" in chunks
        assert "ccv3" in chunks

    def test_rejects_non_png_file(self, tmp_path):
        """Should raise ValueError for non-PNG files."""
        path = tmp_path / "test.png"
        path.write_bytes(b"not a png file")

        with pytest.raises(ValueError, match="Not a valid PNG"):
            read_png_text_chunks(path)

    def test_empty_png_no_text_chunks(self, tmp_path):
        """Should return empty dict for a PNG with no tEXt chunks."""
        png = _PNG_SIGNATURE + _make_ihdr() + _make_iend()
        path = tmp_path / "test.png"
        path.write_bytes(png)

        chunks = read_png_text_chunks(path)

        assert chunks == {}


# ---------------------------------------------------------------------------
# Tests — card JSON extraction from PNG
# ---------------------------------------------------------------------------


class TestExtractCardJson:
    """Tests for extract_card_json()."""

    def test_extracts_v2_card(self, tmp_path):
        """Should extract and decode a V2 character card from PNG."""
        png = _make_character_png(SAMPLE_CARD_V2)
        path = tmp_path / "luna.png"
        path.write_bytes(png)

        result = extract_card_json(path)

        assert result["spec"] == "chara_card_v2"
        assert result["data"]["name"] == "Luna"

    def test_prefers_ccv3_over_chara(self, tmp_path):
        """When both ccv3 and chara chunks exist, ccv3 should win."""
        v2_card = {**SAMPLE_CARD_V2, "spec": "chara_card_v2"}
        v3_card = {**SAMPLE_CARD_V2, "spec": "chara_card_v3", "spec_version": "3.0"}

        v2_b64 = base64.b64encode(json.dumps(v2_card).encode()).decode()
        v3_b64 = base64.b64encode(json.dumps(v3_card).encode()).decode()

        png = (
            _PNG_SIGNATURE
            + _make_ihdr()
            + _make_text_chunk("chara", v2_b64)
            + _make_text_chunk("ccv3", v3_b64)
            + _make_iend()
        )
        path = tmp_path / "test.png"
        path.write_bytes(png)

        result = extract_card_json(path)

        assert result["spec"] == "chara_card_v3"

    def test_raises_on_no_card_data(self, tmp_path):
        """Should raise ValueError when PNG has no character card chunks."""
        png = _PNG_SIGNATURE + _make_ihdr() + _make_iend()
        path = tmp_path / "test.png"
        path.write_bytes(png)

        with pytest.raises(ValueError, match="No character card data found"):
            extract_card_json(path)

    def test_raises_on_invalid_base64(self, tmp_path):
        """Should raise ValueError when tEXt data is not valid base64."""
        data = b"chara\x00not-valid-base64!!!"
        chunk = _make_png_chunk(b"tEXt", data)
        png = _PNG_SIGNATURE + _make_ihdr() + chunk + _make_iend()
        path = tmp_path / "test.png"
        path.write_bytes(png)

        with pytest.raises(ValueError, match="Failed to decode"):
            extract_card_json(path)


# ---------------------------------------------------------------------------
# Tests — read_character_file dispatcher
# ---------------------------------------------------------------------------


class TestReadCharacterFile:
    """Tests for read_character_file()."""

    def test_reads_png_file(self, tmp_path):
        """Should load a CharacterCard from a PNG file."""
        png = _make_character_png(SAMPLE_CARD_V2)
        path = tmp_path / "luna.png"
        path.write_bytes(png)

        card = read_character_file(path)

        assert card.spec == "chara_card_v2"
        assert card.data.name == "Luna"

    def test_reads_json_file(self, tmp_path):
        """Should load a CharacterCard from a JSON file."""
        path = tmp_path / "luna.json"
        path.write_text(json.dumps(SAMPLE_CARD_V2), encoding="utf-8")

        card = read_character_file(path)

        assert card.spec == "chara_card_v2"
        assert card.data.name == "Luna"

    def test_rejects_unsupported_extension(self, tmp_path):
        """Should raise ValueError for unsupported file types."""
        path = tmp_path / "luna.yaml"
        path.write_text("name: Luna")

        with pytest.raises(ValueError, match="Unsupported character file format"):
            read_character_file(path)

    def test_reads_v2_card_with_lorebook(self, tmp_path):
        """Should parse a card with a character_book (lorebook)."""
        card_with_book = {
            "spec": "chara_card_v2",
            "spec_version": "2.0",
            "data": {
                **SAMPLE_CARD_V2["data"],
                "character_book": {
                    "name": "Test Lore",
                    "entries": [
                        {
                            "keys": ["moon"],
                            "content": "The moon is full tonight.",
                            "enabled": True,
                            "insertion_order": 0,
                            "extensions": {},
                        }
                    ],
                    "extensions": {},
                },
            },
        }
        path = tmp_path / "luna.json"
        path.write_text(json.dumps(card_with_book), encoding="utf-8")

        card = read_character_file(path)
        v2 = card.as_v2()

        assert v2.character_book is not None
        assert len(v2.character_book.entries) == 1
        assert v2.character_book.entries[0].keys == ["moon"]
