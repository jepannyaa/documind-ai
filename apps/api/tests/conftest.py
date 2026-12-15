"""Test fixtures: synthetic documents, isolated sqlite DB, auth helpers."""

from __future__ import annotations

import io
import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["EMBEDDING_PROVIDER"] = "local"
os.environ["LLM_PROVIDER"] = "none"
os.environ["EXECUTION_MODE"] = "inline"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["DOCUMIND_STORAGE_DIR"] = tempfile.mkdtemp(prefix="documind-storage-")

import docx
import fitz
import openpyxl
from PIL import Image, ImageDraw

from app.config import settings

settings.database_url = os.environ["DATABASE_URL"]
settings.jwt_secret = "test-secret"

# NOTE: sqlite in-memory + multiple connections requires a shared cache.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
settings.database_url = "sqlite:///:memory:"

from app import models


@pytest.fixture(scope="session")
def engine():
    from sqlalchemy.pool import StaticPool

    engine = models.create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    models.Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def client(engine, monkeypatch, tmp_path):
    import app.main as main_mod
    from app.models import get_session_factory, sessionmaker  # noqa: F401

    # Point storage into tmp
    monkeypatch.setenv("DOCUMIND_STORAGE_DIR", str(tmp_path / "storage"))

    import app.models as app_models

    app_models._engine = engine
    app_models._SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    TestClient.__test_client = True  # marker
    from fastapi.testclient import TestClient as TC

    with TC(main_mod.app) as c:
        # Fresh DB state per test
        from app.models import Base

        Base.metadata.drop_all(engine)
        Base.metadata.create_all(engine)
        from app.middleware import RateLimitMiddleware

        if RateLimitMiddleware._instance:
            RateLimitMiddleware._instance.reset()
        yield c


def _register_and_login(client: TestClient, email: str, username: str, password: str = "secret123") -> dict:
    r = client.post("/api/auth/register", json={"email": email, "username": username, "password": password})
    assert r.status_code == 201, r.text
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture()
def user1_headers(client):
    return _register_and_login(client, "user1@test.dev", "user1")


@pytest.fixture()
def user2_headers(client):
    return _register_and_login(client, "user2@test.dev", "user2")


def make_workspace(client: TestClient, headers: dict, name: str = "ws") -> int:
    r = client.post("/api/workspaces", json={"name": name}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


# ---- synthetic fixture bytes ----

def make_pdf_bytes(text: str = "Invoice total is $1234.50\nContact alice@example.com") -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    y = 72
    for line in text.splitlines():
        page.insert_text((72, y), line, fontsize=11)
        y += 16
    return doc.tobytes()


def make_docx_bytes(text: str = "Quarterly Report") -> bytes:
    d = docx.Document()
    d.add_heading("Summary", level=1)
    d.add_paragraph(text)
    d.add_heading("Details", level=1)
    d.add_paragraph("Revenue grew by 12 percent.")
    table = d.add_table(rows=2, cols=2)
    table.rows[0].cells[0].text = "Item"
    table.rows[0].cells[1].text = "Value"
    table.rows[1].cells[0].text = "Revenue"
    table.rows[1].cells[1].text = "5000"
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


def make_xlsx_bytes() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Budget"
    ws["A1"] = "Category"
    ws["B1"] = "Amount"
    ws["A2"] = "Marketing"
    ws["B2"] = 1500
    ws2 = wb.create_sheet("Forecast")
    ws2["A1"] = "2027-01-01"
    ws2["B1"] = "expected growth 8%"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def make_png_bytes(text: str = "hello world") -> bytes:
    img = Image.new("RGB", (400, 120), "white")
    draw = ImageDraw.Draw(img)
    draw.text((10, 40), text, fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def make_csv_bytes() -> bytes:
    return b"name,amount\nalpha,10\nbeta,20\n"


def make_txt_bytes() -> bytes:
    return b"Notes about the project.\nSecond line with budget of $900.\n"
