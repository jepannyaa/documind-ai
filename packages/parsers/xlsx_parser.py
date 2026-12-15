"""XLSX parser via openpyxl: sheet names, rows with cell refs, values only."""

from __future__ import annotations

import io

import openpyxl  # type: ignore

from packages.parsers.base import KIND_SHEET_ROW, Block, Location, Metadata, NormalizedDocument, sha256_bytes


def parse_xlsx(filename: str, data: bytes) -> NormalizedDocument:
    wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    items: list[Block] = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            values = []
            for cell in row:
                if cell.value is not None:
                    values.append(f"{cell.coordinate}:{cell.value}")
            if values:
                items.append(
                    Block(
                        kind=KIND_SHEET_ROW,
                        text=" | ".join(values),
                        location=Location(sheet_name=ws.title, row=row[0].row if row else None),
                    )
                )
    sheet_count = len(wb.sheetnames)
    wb.close()
    return NormalizedDocument(
        metadata=Metadata(
            filename=filename,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            size=len(data),
            sha256=sha256_bytes(data),
            sheet_count=sheet_count,
        ),
        items=items,
    )
