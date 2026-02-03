"""Character card file parser.

Reads SillyTavern-compatible character cards from PNG files (tEXt chunk
extraction) and standalone JSON files.  Uses stdlib only — no Pillow or
other image libraries required.

PNG character cards embed JSON as base64-encoded text in a ``tEXt`` chunk:

- **V2**: keyword ``chara``, value is ``base64(utf8(TavernCardV2 JSON))``
- **V3**: keyword ``ccv3``, same encoding.  When both chunks exist in a
  single PNG, ``ccv3`` takes precedence.

References:

- Character Card V2 spec: https://github.com/malfoyslastname/character-card-spec-v2
- Character Card V3 spec: https://github.com/kwaroran/character-card-spec-v3
- PNG tEXt chunk: https://www.w3.org/TR/PNG/#11tEXt
"""

import base64
import json
import logging
import struct
from pathlib import Path

from rpbot.prompt.models import CharacterCard

logger = logging.getLogger("rpbot.cardparser")

# PNG files start with this exact 8-byte signature.
_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read_png_text_chunks(path: Path) -> dict[str, str]:
    """Extract all ``tEXt`` chunks from a PNG file.

    Walks the PNG chunk stream and returns a mapping of
    ``{keyword: text}`` for every ``tEXt`` chunk found.

    Args:
        path: Path to the PNG file.

    Returns:
        Dictionary of keyword → text values from tEXt chunks.

    Raises:
        ValueError: If the file is not a valid PNG (bad signature).
    """
    chunks: dict[str, str] = {}

    with open(path, "rb") as f:
        signature = f.read(8)
        if signature != _PNG_SIGNATURE:
            raise ValueError(f"Not a valid PNG file: {path}")

        while True:
            header = f.read(8)
            if len(header) < 8:
                break  # EOF

            length, chunk_type = struct.unpack(">I4s", header)
            chunk_data = f.read(length)
            f.read(4)  # skip CRC

            if chunk_type == b"tEXt" and b"\x00" in chunk_data:
                null_idx = chunk_data.index(b"\x00")
                keyword = chunk_data[:null_idx].decode("latin-1")
                text = chunk_data[null_idx + 1 :].decode("latin-1")
                chunks[keyword] = text
                logger.debug("Found tEXt chunk: keyword=%r (%d bytes)", keyword, len(text))

            elif chunk_type == b"IEND":
                break  # No more chunks after IEND

    return chunks


def extract_card_json(path: Path) -> dict:
    """Extract character card JSON from a PNG file.

    Reads the PNG ``tEXt`` chunks and decodes the character card data.
    Prefers the ``ccv3`` chunk (V3) over ``chara`` (V2) when both exist.

    Args:
        path: Path to the PNG character card file.

    Returns:
        The parsed character card as a dictionary.

    Raises:
        ValueError: If no character card data is found in the PNG, or if
            the base64/JSON decoding fails.
    """
    chunks = read_png_text_chunks(path)

    # Prefer V3 over V2
    raw_b64: str | None = None
    chunk_key: str | None = None
    if "ccv3" in chunks:
        raw_b64 = chunks["ccv3"]
        chunk_key = "ccv3"
    elif "chara" in chunks:
        raw_b64 = chunks["chara"]
        chunk_key = "chara"

    if raw_b64 is None:
        raise ValueError(
            f"No character card data found in PNG: {path} (tEXt chunks: {list(chunks.keys())})"
        )

    try:
        json_bytes = base64.b64decode(raw_b64)
        card_dict = json.loads(json_bytes.decode("utf-8"))
    except (base64.binascii.Error, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ValueError(
            f"Failed to decode character card from '{chunk_key}' chunk in {path}: {exc}"
        ) from exc

    logger.debug(
        "Extracted character card from %s (chunk=%s, spec=%s)",
        path.name,
        chunk_key,
        card_dict.get("spec", "unknown"),
    )
    return card_dict


def read_character_file(path: Path) -> CharacterCard:
    """Read a character card from a PNG or JSON file.

    Dispatches to the appropriate parser based on file extension:

    - ``.png``: Extracts JSON from the ``tEXt`` chunk.
    - ``.json``: Reads the file directly as JSON.

    Args:
        path: Path to the character card file.

    Returns:
        A validated :class:`CharacterCard` Pydantic model.

    Raises:
        ValueError: If the file format is unsupported, the file contains
            no valid character card data, or validation fails.
    """
    suffix = path.suffix.lower()

    if suffix == ".png":
        card_dict = extract_card_json(path)
    elif suffix == ".json":
        with open(path, encoding="utf-8") as f:
            card_dict = json.load(f)
    else:
        raise ValueError(f"Unsupported character file format: {suffix} ({path})")

    card = CharacterCard.model_validate(card_dict)
    logger.info(
        "Loaded character card: %s (spec=%s, file=%s)", card.data.name, card.spec, path.name
    )
    return card
