"""Extractors turn a page into a title, a content hash and signals.

The generic extractor works on any page. A site-specific extractor is a module
in this package with an `extract(html: str, url: str) -> Extracted` function;
name it in pipeline/sources.yaml under `overrides.<program-id>.extractor`.
"""

from __future__ import annotations

import importlib
from typing import Callable

from .generic import Extracted, extract as generic_extract

Extractor = Callable[[str, str], Extracted]


def get_extractor(name: str | None) -> Extractor:
    if not name or name == "generic":
        return generic_extract
    module = importlib.import_module(f"{__name__}.{name}")
    return module.extract


__all__ = ["Extracted", "Extractor", "get_extractor", "generic_extract"]
