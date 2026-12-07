"""Bound and isolate administrator document uploads before indexing."""
import hmac
from pathlib import Path
import tempfile

MAX_UPLOAD_BYTES = 10 * 1024 * 1024

def valid_admin_key(expected, supplied):
    return bool(expected and expected != "change-me" and supplied and
                hmac.compare_digest(expected.encode("utf-8"), supplied.encode("utf-8")))

async def save_upload(upload, directory, suffix, limit=MAX_UPLOAD_BYTES):
    size = 0
    path = None
    try:
        with tempfile.NamedTemporaryFile(dir=directory, suffix=suffix, delete=False) as out:
            path = Path(out.name)
            while True:
                block = await upload.read(64 * 1024)
                if not block:
                    break
                size += len(block)
                if size > limit:
                    raise ValueError("Document exceeds upload size limit")
                out.write(block)
        if not size:
            raise ValueError("Document is empty")
        return path
    except BaseException:
        if path is not None:
            path.unlink(missing_ok=True)
        raise
