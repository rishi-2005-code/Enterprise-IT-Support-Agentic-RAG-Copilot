from pathlib import Path
from fastapi import APIRouter, UploadFile, File, HTTPException, Header
from pydantic import BaseModel, Field
from app.core.config import get_settings
from app.rag.workflow import ask
from app.rag.vectorstore import add_documents 
from app.services.ingestion import load_file, chunk_documents, SUPPORTED
from app.services.audit import write_audit
from app.services.uploads import valid_admin_key, save_upload, source_name

router = APIRouter(prefix="/api")
settings = get_settings()

class ChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=3000)


@router.get("/health")
def health():
    return {"status": "ok", "service": settings.app_name}


@router.post("/chat")
def chat(payload: ChatRequest):
    try:
        result = ask(payload.question)
        write_audit(payload.question, result["source_used"], result.get("trace", []))

        return {
            "answer": result["answer"],
            "source_used": result["source_used"],
            "trace": result.get("trace", []),
            "citations": result.get("citations", []),
            "rewritten_query": result.get("current_query", payload.question),

        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc



@router.post("/ingest")
async def ingest(file: UploadFile = File(...), x_admin_key: str = Header(default="")):
    dest = None
    try:
        if not valid_admin_key(settings.admin_api_key, x_admin_key):
            raise HTTPException(status_code=401, detail="Invalid admin key")
        try:
            original = source_name(file.filename)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        suffix = Path(original).suffix.lower()
        if suffix not in SUPPORTED:
            raise HTTPException(status_code=400, detail=f"Supported: {', '.join(sorted(SUPPORTED))}")
        upload_dir = Path(settings.upload_dir)
        upload_dir.mkdir(parents=True, exist_ok=True)
        try:
            dest = await save_upload(file, upload_dir, suffix)
        except ValueError as exc:
            raise HTTPException(status_code=413 if "size limit" in str(exc) else 400,
                                detail=str(exc)) from exc
        docs = load_file(dest)
        for doc in docs:
            doc.metadata["source"] = original
        chunks = chunk_documents(docs)
        if not chunks:
            raise HTTPException(status_code=400, detail="No indexable content found")
        ids = add_documents(chunks)
        return {"message":"Document indexed","file":original,"chunks":len(chunks),"ids_created":len(ids)}
    finally:
        try:
            if dest is not None:
                dest.unlink(missing_ok=True)
        finally:
            await file.close()
