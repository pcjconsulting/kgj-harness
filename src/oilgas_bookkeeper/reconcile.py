from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel


@dataclass(frozen=True)
class Discrepancy:
    path: str
    text_value: Any
    vision_value: Any
    reason: str

    def serializable(self) -> dict[str, Any]:
        return {key: _json_value(value) for key, value in asdict(self).items()}


def _json_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    return value


def compare_payloads(text_payload: BaseModel, vision_payload: BaseModel) -> list[Discrepancy]:
    if type(text_payload) is not type(vision_payload):
        return [Discrepancy("$", type(text_payload).__name__, type(vision_payload).__name__, "payload types differ")]
    discrepancies: list[Discrepancy] = []
    _compare(text_payload.model_dump(), vision_payload.model_dump(), "$", discrepancies)
    return discrepancies


def _compare(left: Any, right: Any, path: str, out: list[Discrepancy]) -> None:
    if isinstance(left, dict) and isinstance(right, dict):
        for key in sorted(left.keys() | right.keys()):
            child = f"{path}.{key}"
            if key not in left or key not in right:
                out.append(Discrepancy(child, left.get(key), right.get(key), "field missing"))
            else:
                _compare(left[key], right[key], child, out)
        return
    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            out.append(Discrepancy(path, len(left), len(right), "line-item counts differ"))
        for index, (left_item, right_item) in enumerate(zip(left, right)):
            _compare(left_item, right_item, f"{path}[{index}]", out)
        return
    # Pydantic has already normalized valid numeric and date representations.
    if left != right:
        out.append(Discrepancy(path, left, right, "values differ"))

