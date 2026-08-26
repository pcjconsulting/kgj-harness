from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from .export import write_csv
from .extractors import DualPathExtractor
from .models import DocumentPayload
from .reconcile import Discrepancy, compare_payloads


@dataclass(frozen=True)
class ProcessResult:
    document_type: Literal["jib", "run"]
    status: Literal["approved", "review_required"]
    output_path: Path
    discrepancies: tuple[Discrepancy, ...] = ()


class BookkeeperHarness:
    def __init__(
        self,
        output_dir: Path,
        text_model: str | None = None,
        vision_model: str | None = None,
        dpi: int = 200,
    ):
        self.output_dir = output_dir
        self.extractor = DualPathExtractor(
            text_model or os.getenv("OPENAI_TEXT_MODEL", "gpt-5.2"),
            vision_model or os.getenv("OPENAI_VISION_MODEL", "gpt-5.2"),
            dpi,
        )

    async def process(self, document_type: Literal["jib", "run"], pdf_path: Path) -> ProcessResult:
        self._validate_pdf(pdf_path)
        if document_type == "jib":
            text_payload, vision_payload = await self.extractor.extract_jib(pdf_path)
        elif document_type == "run":
            text_payload, vision_payload = await self.extractor.extract_run(pdf_path)
        else:
            raise ValueError(f"unsupported document type: {document_type}")
        return self._route(document_type, pdf_path, text_payload, vision_payload)

    def _route(
        self,
        document_type: Literal["jib", "run"],
        pdf_path: Path,
        text_payload: DocumentPayload,
        vision_payload: DocumentPayload,
    ) -> ProcessResult:
        discrepancies = compare_payloads(text_payload, vision_payload)
        base = f"{pdf_path.stem}.{document_type}"
        if discrepancies:
            review_path = self.output_dir / "review" / f"{base}.review.json"
            review_path.parent.mkdir(parents=True, exist_ok=True)
            review = {
                "status": "review_required",
                "source_pdf": str(pdf_path.resolve()),
                "document_type": document_type,
                "discrepancies": [item.serializable() for item in discrepancies],
                "GLPayload1_text": text_payload.model_dump(mode="json"),
                "GLPayload2_vision": vision_payload.model_dump(mode="json"),
            }
            review_path.write_text(json.dumps(review, indent=2), encoding="utf-8")
            return ProcessResult(document_type, "review_required", review_path, tuple(discrepancies))

        csv_path = self.output_dir / "approved" / f"{base}.csv"
        write_csv(text_payload, csv_path)
        return ProcessResult(document_type, "approved", csv_path)

    @staticmethod
    def _validate_pdf(pdf_path: Path) -> None:
        if not pdf_path.is_file():
            raise FileNotFoundError(pdf_path)
        if pdf_path.suffix.lower() != ".pdf":
            raise ValueError(f"expected a PDF file: {pdf_path}")

