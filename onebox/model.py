from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Field:
    label: str
    value: str
    copy: bool = True


@dataclass
class Hit:
    kind: str
    title: str
    confidence: float
    copy: str | None = None
    summary: str = ""
    fields: list[Field] = field(default_factory=list)
    links: list[dict[str, str]] = field(default_factory=list)
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "title": self.title,
            "confidence": self.confidence,
            "copy": self.copy,
            "summary": self.summary,
            "fields": [
                {"label": f.label, "value": f.value, "copy": f.copy} for f in self.fields
            ],
            "links": self.links,
            "extra": self.extra,
        }
