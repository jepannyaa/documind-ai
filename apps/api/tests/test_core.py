"""Auth, upload/parse, duplicate, validation, isolation, export, audit, rate-limit tests."""

from __future__ import annotations

from conftest import (
    make_csv_bytes,
    make_docx_bytes,
    make_pdf_bytes,
    make_png_bytes,
    make_txt_bytes,
    make_workspace,
    make_xlsx_bytes,
)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_login_me(client):
    r = client.post("/api/auth/register", json={"email": "a@b.co", "username": "a", "password": "secret123"})
    assert r.status_code == 201
    r = client.post("/api/auth/login", json={"email": "a@b.co", "password": "secret123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "a@b.co"


def test_bad_credentials(client):
    r = client.post("/api/auth/login", json={"email": "nobody@x.co", "password": "wrong"})
    assert r.status_code == 401


def test_me_requires_token(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def _upload(client, headers, ws_id, files):
    return client.post(f"/api/workspaces/{ws_id}/documents", files=files, headers=headers)


def test_upload_and_parse_pdf(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    r = _upload(client, user1_headers, ws, [("files", ("invoice.pdf", make_pdf_bytes(), "application/pdf"))])
    assert r.status_code == 201, r.text
    body = r.json()
    assert body[0]["document"]["status"] in ("pending", "processing", "processed")
    doc_id = body[0]["document"]["id"]

    detail = client.get(f"/api/documents/{doc_id}", headers=user1_headers).json()
    assert detail["status"] == "processed"
    assert detail["metadata"]["page_count"] == 1
    text = client.get(f"/api/documents/{doc_id}/text", headers=user1_headers).json()["text"]
    assert "Invoice total" in text or "alice@example.com" in text


def test_upload_docx(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    r = _upload(client, user1_headers, ws, [("files", ("report.docx", make_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))])
    assert r.status_code == 201
    doc_id = r.json()[0]["document"]["id"]
    detail = client.get(f"/api/documents/{doc_id}", headers=user1_headers).json()
    assert detail["status"] == "processed"
    assert any(s["title"] == "Summary" for s in detail["sections"])
    assert detail["tables"], "docx table should be captured"


def test_upload_xlsx(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    r = _upload(client, user1_headers, ws, [("files", ("budget.xlsx", make_xlsx_bytes(), "application/vnd.ms-excel"))])
    assert r.status_code == 201
    doc_id = r.json()[0]["document"]["id"]
    detail = client.get(f"/api/documents/{doc_id}", headers=user1_headers).json()
    assert detail["status"] == "processed"
    assert detail["metadata"]["sheet_count"] == 2
    sheet_names = [s["sheet_name"] for s in detail["sheets"]]
    assert "Budget" in sheet_names and "Forecast" in sheet_names


def test_upload_txt_and_csv(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    r = _upload(
        client,
        user1_headers,
        ws,
        [
            ("files", ("notes.txt", make_txt_bytes(), "text/plain")),
            ("files", ("data.csv", make_csv_bytes(), "text/csv")),
        ],
    )
    assert r.status_code == 201, r.text
    assert len(r.json()) == 2


def test_upload_png_ocr(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    r = _upload(client, user1_headers, ws, [("files", ("scan.png", make_png_bytes("hello world"), "image/png"))])
    assert r.status_code == 201, r.text
    doc_id = r.json()[0]["document"]["id"]
    detail = client.get(f"/api/documents/{doc_id}", headers=user1_headers).json()
    assert detail["status"] == "processed"
    text = client.get(f"/api/documents/{doc_id}/text", headers=user1_headers).json()["text"].lower()
    assert "hello" in text or "world" in text  # OCR output


def test_duplicate_rejected_409(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    payload = ("doc.pdf", make_pdf_bytes(), "application/pdf")
    r1 = _upload(client, user1_headers, ws, [("files", payload)])
    assert r1.status_code == 201
    r2 = _upload(client, user1_headers, ws, [("files", payload)])
    assert r2.status_code == 409


def test_forbidden_extension_rejected(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    r = _upload(client, user1_headers, ws, [("files", ("evil.exe", b"MZ...", "application/octet-stream"))])
    assert r.status_code == 415


def test_oversized_rejected(client, user1_headers, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "max_upload_mb", 1)
    ws = make_workspace(client, user1_headers)
    big = b"%PDF-1.4\n" + b"x" * (2 * 1024 * 1024)
    r = _upload(client, user1_headers, ws, [("files", ("big.pdf", big, "application/pdf"))])
    assert r.status_code == 413


def test_magic_byte_mismatch_rejected(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    r = _upload(client, user1_headers, ws, [("files", ("fake.pdf", b"not a pdf at all", "application/pdf"))])
    assert r.status_code == 415


def test_workspace_isolation(client, user1_headers, user2_headers):
    ws1 = make_workspace(client, user1_headers)
    r = _upload(client, user1_headers, ws1, [("files", ("secret.pdf", make_pdf_bytes("top secret data"), "application/pdf"))])
    doc_id = r.json()[0]["document"]["id"]

    # user2 cannot read the doc
    assert client.get(f"/api/documents/{doc_id}", headers=user2_headers).status_code in (403, 404)
    # user2 cannot see it in listing
    make_workspace(client, user2_headers)
    r = client.get(f"/api/workspaces/{ws1}/documents", headers=user2_headers)
    assert r.status_code in (403, 404)
    # user2 cannot delete
    assert client.delete(f"/api/documents/{doc_id}", headers=user2_headers).status_code in (403, 404)


def test_list_documents_with_filters(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    _upload(client, user1_headers, ws, [("files", ("alpha.txt", make_txt_bytes(), "text/plain"))])
    _upload(client, user1_headers, ws, [("files", ("beta.csv", make_csv_bytes(), "text/csv"))])
    r = client.get(f"/api/workspaces/{ws}/documents", headers=user1_headers)
    assert r.status_code == 200
    names = [d["original_filename"] for d in r.json()]
    assert "alpha.txt" in names and "beta.csv" in names
    r = client.get(f"/api/workspaces/{ws}/documents?query=alpha", headers=user1_headers)
    assert [d["original_filename"] for d in r.json()] == ["alpha.txt"]


def test_delete_document(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    r = _upload(client, user1_headers, ws, [("files", ("del.txt", make_txt_bytes(), "text/plain"))])
    doc_id = r.json()[0]["document"]["id"]
    assert client.delete(f"/api/documents/{doc_id}", headers=user1_headers).status_code == 204
    assert client.get(f"/api/documents/{doc_id}", headers=user1_headers).status_code == 404


def test_export_formats(client, user1_headers):
    ws = make_workspace(client, user1_headers)
    r = _upload(client, user1_headers, ws, [("files", ("exp.txt", make_txt_bytes(), "text/plain"))])
    doc_id = r.json()[0]["document"]["id"]
    for fmt, mtype in (("json", "application/json"), ("md", "text/markdown"), ("csv", "text/csv")):
        resp = client.get(f"/api/documents/{doc_id}/export?format={fmt}", headers=user1_headers)
        assert resp.status_code == 200, (fmt, resp.text)
        assert mtype in resp.headers["content-type"]
        assert len(resp.content) > 0


def test_audit_log_written(client, user1_headers, engine):
    from app.models import AuditLog, sessionmaker

    ws = make_workspace(client, user1_headers)
    _upload(client, user1_headers, ws, [("files", ("aud.txt", make_txt_bytes(), "text/plain"))])
    Session = sessionmaker(bind=engine)
    db = Session()
    actions = [a.action for a in db.query(AuditLog).all()]
    db.close()
    assert "auth.register" in actions
    assert "document.upload" in actions


def test_rate_limit_triggers(client, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "rate_limit_auth_max", 3)
    monkeypatch.setattr(settings, "rate_limit_window_seconds", 60)
    codes = []
    for i in range(6):
        r = client.post("/api/auth/login", json={"email": f"u{i}@x.co", "password": "nope"})
        codes.append(r.status_code)
    assert 429 in codes
