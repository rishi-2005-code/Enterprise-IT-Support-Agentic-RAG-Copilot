"""Bound and isolate administrator document uploads before indexing."""
import hmac
import re
import unicodedata
from pathlib import Path
import tempfile

MAX_UPLOAD_BYTES = 10 * 1024 * 1024

def valid_admin_key(expected, supplied):
    return bool(isinstance(expected,str) and isinstance(supplied,str) and
                expected and expected != "change-me" and supplied and
                hmac.compare_digest(expected.encode("utf-8"), supplied.encode("utf-8")))

def source_name(filename):
    """Keep a basename suitable for storage as citation metadata."""
    if not isinstance(filename,str):
        raise ValueError("Invalid document filename")
    name=filename.replace("\\","/").rsplit("/",1)[-1]
    if (not name.strip() or name in (".","..") or len(name)>240
            or any(unicodedata.category(ch).startswith("C") for ch in name)):
        raise ValueError("Invalid document filename")
    return name

async def save_upload(upload, directory, suffix, limit=MAX_UPLOAD_BYTES):
    if type(limit) is not int or not 0<limit<=MAX_UPLOAD_BYTES:
        raise ValueError("Invalid upload size limit")
    if not isinstance(suffix,str) or not re.fullmatch(r"\.[a-zA-Z0-9]{1,12}",suffix):
        raise ValueError("Invalid upload suffix")
    size = 0
    path = None
    try:
        with tempfile.NamedTemporaryFile(dir=directory, suffix=suffix, delete=False) as out:
            path = Path(out.name)
            while True:
                block = await upload.read(64 * 1024)
                if not isinstance(block,bytes):
                    raise ValueError("Invalid upload stream")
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
