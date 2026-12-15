"""Search, QA, extraction, comparison, stats tests."""

from __future__ import annotations

from conftest import make_docx_bytes, make_pdf_bytes, make_txt_bytes, make_workspace, make_xlsx_bytes


def _upload_one(client, headers, ws, filename, data, mime):
    r = client.post(f"/api/workspaces/{ws}/documents", files=[("files", (filename, data, mime))], headers=headers)
    assert r.status_code == 201, r.text
    doc_id = r.json()[0]["document"]["id"]
    detail = client.get(f"/api/documents/{doc_id}", headers=headers).json()
    assert detail["status"] == "processed", detail.get("error")
    return doc_id


def test_search_returns_correct_chunk(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    _upload_one(client, user1_headers, ws, "a.txt", b"The quarterly budget for marketing is 1500 dollars.\n", "text/plain")
    _upload_one(client, user1_headers, ws, "b.txt", b"Our office cats are named Pixel and Sprocket.\n", "text/plain")

    r = client.post(
        f"/api/workspaces/{ws}/search",
        json={"query": "marketing budget", "mode": "semantic", "top_k": 3},
        headers=user1_headers,
    )
    assert r.status_code == 200, r.text
    results = r.json()["results"]
    assert results
    top = results[0]
    assert top["filename"] == "a.txt"
    assert top["document_id"] and top["chunk_id"]
    assert "budget" in top["text"].lower()
    assert "page_number" in top

    # keyword mode
    r = client.post(f"/api/workspaces/{ws}/search", json={"query": "Pixel", "mode": "keyword", "top_k": 2}, headers=user1_headers)
    assert r.json()["results"][0]["filename"] == "b.txt"

    # hybrid mode
    r = client.post(f"/api/workspaces/{ws}/search", json={"query": "budget", "mode": "hybrid", "top_k": 2}, headers=user1_headers)
    assert r.status_code == 200


def test_search_isolated_by_workspace(client, user1_headers, user2_headers):
    ws1 = make_workspace(client, user1_headers)
    _upload_one(client, user1_headers, ws1, "secret.txt", b"classified launch codes are hidden here.\n", "text/plain")
    ws2 = make_workspace(client, user2_headers)
    r = client.post(f"/api/workspaces/{ws2}/search", json={"query": "launch codes", "mode": "semantic"}, headers=user2_headers)
    assert r.status_code == 200
    assert r.json()["results"] == []
    # non-member gets 403
    r = client.post(f"/api/workspaces/{ws1}/search", json={"query": "x", "mode": "semantic"}, headers=user2_headers)
    assert r.status_code == 403


def test_qa_grounded_answer_with_citations(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    _upload_one(client, user1_headers, ws, "facts.txt", b"The project deadline is 2027-03-01.\nThe budget is 5000 dollars.\n", "text/plain")
    r = client.post(f"/api/workspaces/{ws}/conversations", json={"title": "t", "document_ids": []}, headers=user1_headers)
    assert r.status_code == 201, r.text
    conv_id = r.json()["id"]
    r = client.post(f"/api/conversations/{conv_id}/messages", json={"question": "What is the project deadline?"}, headers=user1_headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert "2027-03-01" in body["answer"]
    assert body["sources"], "citation required"
    src = body["sources"][0]
    assert src["document_id"] and src["filename"] == "facts.txt" and "deadline" in src["excerpt"].lower()
    # conversation history persisted
    detail = client.get(f"/api/conversations/{conv_id}", headers=user1_headers).json()
    assert len(detail["messages"]) == 2


def test_qa_not_available_path(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    _upload_one(client, user1_headers, ws, "plain.txt", b"Simple everyday office notes about snacks.\n", "text/plain")
    r = client.post(f"/api/workspaces/{ws}/conversations", json={"title": "t", "document_ids": []}, headers=user1_headers)
    conv_id = r.json()["id"]
    r = client.post(f"/api/conversations/{conv_id}/messages", json={"question": "zzzqqq unrelated quantum chromodynamics xyzzy"}, headers=user1_headers)
    assert r.status_code == 200
    assert "not available in the indexed documents" in r.json()["answer"]


def test_conversation_scoped_to_documents(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    d1 = _upload_one(client, user1_headers, ws, "one.txt", b"Apples are red fruits.\n", "text/plain")
    _upload_one(client, user1_headers, ws, "two.txt", b"Lemons are yellow citrus.\n", "text/plain")
    r = client.post(f"/api/workspaces/{ws}/conversations", json={"title": "t", "document_ids": [d1]}, headers=user1_headers)
    conv_id = r.json()["id"]
    detail = client.get(f"/api/conversations/{conv_id}", headers=user1_headers).json()
    assert detail["document_ids"] == [d1]
    r = client.post(f"/api/conversations/{conv_id}/messages", json={"question": "lemons"}, headers=user1_headers)
    assert r.status_code == 200
    # answer should NOT cite d2 content (lemons) since conversation scoped to d1
    body = r.json()
    assert all(s["document_id"] == d1 for s in body["sources"])


def test_extraction_found_and_missing(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    doc_id = _upload_one(client, user1_headers, ws, "inv.txt", b"Invoice number: INV-2026-77\nVendor: Acme Corp\nTotal due: $450\n", "text/plain")
    r = client.post(
        f"/api/documents/{doc_id}/extract",
        json={"schema": [
            {"name": "invoice_number", "type": "string", "description": "the invoice number"},
            {"name": "shipping_weight", "type": "string", "description": "weight in kg of shipment"},
        ]},
        headers=user1_headers,
    )
    assert r.status_code == 200, r.text
    fields = {f["name"]: f for f in r.json()["fields"]}
    assert fields["invoice_number"]["status"] == "found"
    assert "INV-2026-77" in fields["invoice_number"]["value"]
    assert fields["shipping_weight"]["status"] == "missing"
    assert fields["shipping_weight"]["value"] is None
    if fields["invoice_number"]["source"]:
        assert fields["invoice_number"]["source"]["document_id"] == doc_id


def test_extract_xlsx_field(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    doc_id = _upload_one(client, user1_headers, ws, "sheet.xlsx", make_xlsx_bytes(), "application/vnd.ms-excel")
    r = client.post(
        f"/api/documents/{doc_id}/extract",
        json={"schema": [{"name": "Category", "type": "string", "description": "budget category"}]},
        headers=user1_headers,
    )
    assert r.status_code == 200
    fields = r.json()["fields"]
    assert fields[0]["status"] in ("found", "missing")  # sheet content may match header
    if fields[0]["value"] is not None:
        assert fields[0]["source"]["sheet_name"] == "Budget"


def test_compare_added_removed_modified(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    old_text = b"The quick brown fox.\nCommon line stays here.\nOld policy retired line.\n"
    new_text = b"The quick red fox.\nCommon line stays here.\nBrand new policy line added.\n"
    a = _upload_one(client, user1_headers, ws, "old.txt", old_text, "text/plain")
    b = _upload_one(client, user1_headers, ws, "new.txt", new_text, "text/plain")
    r = client.post(f"/api/workspaces/{ws}/compare", json={"document_id_a": a, "document_id_b": b}, headers=user1_headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert any("new policy line" in ln.lower() for ln in body["added"])
    assert any("retired line" in ln.lower() for ln in body["removed"])
    assert any("fox" in m["before"].lower() for m in body["modified"])
    assert body["summary"]


def test_compare_pdf_documents(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    a = _upload_one(client, user1_headers, ws, "v1.pdf", make_pdf_bytes("Total: 100 dollars\n"), "application/pdf")
    b = _upload_one(client, user1_headers, ws, "v2.pdf", make_pdf_bytes("Total: 150 dollars\nExtra clause applies.\n"), "application/pdf")
    r = client.post(f"/api/workspaces/{ws}/compare", json={"document_id_a": a, "document_id_b": b}, headers=user1_headers)
    assert r.status_code == 200
    body = r.json()
    assert any("150" in ln for ln in body["added"]) or any("150" in m["after"] for m in body["modified"])


def test_stats(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    _upload_one(client, user1_headers, ws, "s.txt", make_txt_bytes(), "text/plain")
    r = client.get(f"/api/workspaces/{ws}/stats", headers=user1_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert body["processed"] == 1
    assert body["failed"] == 0
    assert body["storage_bytes"] > 0
    assert body["recent"] and body["recent"][0]["filename"] == "s.txt"


def test_document_detail_structure(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    doc_id = _upload_one(client, user1_headers, ws, "d.docx", make_docx_bytes(), "application/msword")
    detail = client.get(f"/api/documents/{doc_id}", headers=user1_headers).json()
    for key in ("metadata", "pages", "sections", "tables", "sheets", "ai_summary", "entities"):
        assert key in detail
    assert detail["ai_summary"]
    assert "emails" in detail["entities"]


def test_reprocess(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    doc_id = _upload_one(client, user1_headers, ws, "rp.txt", make_txt_bytes(), "text/plain")
    r = client.post(f"/api/documents/{doc_id}/reprocess", headers=user1_headers)
    assert r.status_code == 200
    detail = client.get(f"/api/documents/{doc_id}", headers=user1_headers).json()
    assert detail["status"] == "processed"
