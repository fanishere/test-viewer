"""POST /api/testruns/ — upload and parse JUnit XML results (SHU-156).

Contract (refined via design review 12-09):
- multipart/form-data: one or more .xml parts OR exactly one .zip part
  (never both); optional `name` field overrides the run name;
- file kind by filename extension (case-insensitive); declared
  content-type ignored;
- total upload < 30 MB and, for zips, < 100 MB uncompressed — both 400;
- every validation failure is the uniform 400 body (no 413, no 422);
- fail fast: nothing persists unless every file parses;
- 201 with run summary {id, name, received_at, totals}.
"""

from __future__ import annotations

import io
import zipfile

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse
from starlette.datastructures import FormData
from starlette.formparsers import MultiPartException

from python_multipart.exceptions import MultipartParseError

from app import db, junit, queries, repository

router = APIRouter(prefix="/api/testruns")

MAX_UPLOAD_BYTES = 30 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024

_XML_SUFFIX = ".xml"
_ZIP_SUFFIX = ".zip"
_KINDS_MESSAGE = "Upload xml file or zip of xml files only."
_OVERSIZE_MESSAGE = "Upload exceeds 30 MB limit."
_BAD_ZIP_MESSAGE = "not a valid zip file."


def _is_macos_junk(entry: str) -> bool:
    # Component-wise: __MACOSX as a directory segment or .DS_Store as a
    # file name, in any directory — never a substring of a longer name.
    parts = entry.split("/")
    return "__MACOSX" in parts or ".DS_Store" in parts


class _ValidationError(ValueError):
    """Request-shape problem; rendered as the uniform 400 body."""


def _error_400(message: str) -> JSONResponse:
    return JSONResponse(status_code=400, content={"status": 400, "errors": [{"message": message}]})


def _ext(filename: str | None) -> str:
    base = filename.rsplit("/", 1)[-1] if filename else ""
    return base[base.rfind(".") :].lower() if "." in base else ""


async def _read_parts(form: FormData) -> tuple[list[tuple[str, bytes]], str | None]:
    """Collect file parts + optional `name` field, enforcing kind and size."""
    files: list[tuple[str, bytes]] = []
    name: str | None = None
    total = 0
    zips = 0
    for field, value in form.multi_items():
        if isinstance(value, str):
            if field == "name" and name is None:
                name = value.strip() or None
            continue
        filename = value.filename or ""
        ext = _ext(filename)
        if ext not in (_XML_SUFFIX, _ZIP_SUFFIX):
            raise _ValidationError(_KINDS_MESSAGE)
        data = await value.read()
        total += len(data)
        if total >= MAX_UPLOAD_BYTES:
            raise _ValidationError(_OVERSIZE_MESSAGE)
        if ext == _ZIP_SUFFIX:
            zips += 1
        files.append((filename, data))
    # one or more xml parts, or exactly one zip part — never both
    if zips > 1 or (zips == 1 and len(files) > 1) or not files:
        raise _ValidationError(_KINDS_MESSAGE)
    return files, name


def _unzip(zipped: tuple[str, bytes]) -> list[tuple[str, bytes]]:
    """Extract xml entries from one zip, enforcing the bomb guard."""
    filename, data = zipped
    out: list[tuple[str, bytes]] = []
    total = 0
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, RuntimeError, zipfile.LargeZipFile):
        raise _ValidationError(f"{filename}: {_BAD_ZIP_MESSAGE}") from None
    with zf:
        for info in zf.infolist():
            entry = info.filename
            if info.is_dir() or _is_macos_junk(entry):
                continue
            if _ext(entry) != _XML_SUFFIX:
                raise _ValidationError(
                    f"{filename}: entry '{entry}' is not an xml file. {_KINDS_MESSAGE}"
                )
            try:
                content = zf.read(info)
            except (zipfile.BadZipFile, RuntimeError):
                raise _ValidationError(f"{filename}: {_BAD_ZIP_MESSAGE}") from None
            total += len(content)
            if total > MAX_UNCOMPRESSED_BYTES:
                raise _ValidationError(f"{filename}: zip contents exceed 100 MB limit.")
            out.append((entry, content))
    if not out:
        raise _ValidationError(f"{filename}: zip contains no xml files.")
    return out


# Both spellings answer 201 directly; no 307 redirect between them.
@router.post("", status_code=201)
@router.post("/", status_code=201)
async def create_test_run(request: Request):
    try:
        # max_part_size defaults to 1 MB in starlette; raise it to our own
        # total-upload cap so parts stream through for size checking here.
        form = await request.form(max_part_size=MAX_UPLOAD_BYTES)

        files, name = await _read_parts(form)
        if _ext(files[0][0]) == _ZIP_SUFFIX:
            files = _unzip(files[0])
        upload = junit.parse_upload(files)
        # run name precedence: multipart name field > first testsuites@name
        run_name = name or upload.run_name
        with db.session() as session:
            run_id, received_at = repository.persist_run(session, upload, run_name)
    except MultiPartException as exc:
        # starlette enforces max_part_size during parse; surface it with the
        # friendly oversize wording instead of "malformed".
        if "exceeded maximum size" in str(exc):
            return _error_400(_OVERSIZE_MESSAGE)
        return _error_400("Malformed multipart upload.")
    except MultipartParseError:
        return _error_400("Malformed multipart upload.")
    except (_ValidationError, junit.JUnitParseError) as exc:
        return _error_400(str(exc))
    return {
        "id": run_id,
        "name": run_name,
        "received_at": queries.iso_z(received_at),
        "totals": upload.totals(),
    }


@router.get("")
@router.get("/")
def list_test_runs(
    page: str | None = Query(
        default=None,
        description="1-based page number; missing/non-numeric → 1, clamped to the last page.",
    ),
    per_page: int = Query(default=10, ge=1, le=100),
):
    """List runs, newest first (SHU-152; envelope per SHU-153 §3)."""
    with db.session() as session:
        return queries.list_test_runs(session, page, per_page)


@router.get("/{run_id}")
def get_test_run(run_id: int):
    """One run with its suites and cases (SHU-152; header per SHU-153 §3)."""
    with db.session() as session:
        body = queries.get_test_run(session, run_id)
    if body is None:
        return JSONResponse(status_code=404, content={"detail": "test run not found"})
    return body
