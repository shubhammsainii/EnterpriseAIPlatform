import uuid
from datetime import datetime, timezone
from pathlib import Path
from fastapi.middleware.cors import CORSMiddleware
from backend.llm import generate_answer

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import fitz
from fastapi import File, HTTPException, UploadFile

from backend.document_processor import chunk_text
from backend.vector_store import add_chunks

from pydantic import BaseModel
from backend.vector_store import search_chunks

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB

app = FastAPI(title="Enterprise AI Platform", version="0.1.0")

class SearchRequest(BaseModel):
    query: str
    top_k: int = 3

class AskRequest(BaseModel):
    question: str
    top_k: int = 3
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten this before production
    allow_methods=["*"],
    allow_headers=["*"],
)

# Temporary in-memory registry. database.py will replace this in a later step.
# Files are saved as "<id>__<original name>", so the registry can be rebuilt on startup.
DOCUMENTS: dict[str, dict] = {}


def _load_existing_documents() -> None:
    for path in UPLOAD_DIR.glob("*__*"):
        doc_id, _, name = path.name.partition("__")
        stat = path.stat()
        DOCUMENTS[doc_id] = {
            "id": doc_id,
            "filename": name,
            "size_bytes": stat.st_size,
            "uploaded_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
            "path": str(path),
        }


_load_existing_documents()


class ChatRequest(BaseModel):
    question: str


@app.get("/")
def root():
    return {"message": "Welcome to the Enterprise AI Platform API", "docs": "/docs"}


@app.get("/health")
def health():
    return {
        "status": "ok",
        "time": datetime.now(timezone.utc).isoformat(),
        "documents": len(DOCUMENTS),
    }


@app.post("/upload", status_code=201)

async def upload_document(file: UploadFile = File(...)):
    name = Path(file.filename or "").name
    if not name:
        raise HTTPException(status_code=400, detail="Missing filename")

    ext = Path(name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    content = await file.read()

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 20 MB)")

    if not content:
        raise HTTPException(status_code=400, detail="File is empty")

    doc_id = uuid.uuid4().hex[:12]
    path = UPLOAD_DIR / f"{doc_id}__{name}"
    path.write_bytes(content)

    # Step 1: Extract text
    try:
        if ext == ".pdf":
            with fitz.open(stream=content, filetype="pdf") as pdf:
                extracted_text = "\n".join(
                    page.get_text() for page in pdf
                )
                page_count = len(pdf)

        else:
            extracted_text = content.decode("utf-8")
            page_count = None

    except Exception:
        path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail="Could not extract text from this document."
        )

    if not extracted_text.strip():
        path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=400,
            detail="No readable text found in the document."
        )

    # Step 2: Split text into chunks
    chunks = chunk_text(extracted_text)

    # Step 3: Generate embeddings and store in ChromaDB
    try:
        chunks_stored = add_chunks(
            document_id=doc_id,
            filename=name,
            chunks=chunks
        )
    except Exception as error:
        path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to store document embeddings: {str(error)}"
        )

    # Step 4: Save document metadata
    record = {
        "id": doc_id,
        "filename": name,
        "size_bytes": len(content),
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "path": str(path),
        "characters_extracted": len(extracted_text),
        "page_count": page_count,
        "chunks_stored": chunks_stored,
    }

    DOCUMENTS[doc_id] = record

    return {
        k: v for k, v in record.items() if k != "path"
    }


@app.get("/documents")
def list_documents():
    docs = [{k: v for k, v in d.items() if k != "path"} for d in DOCUMENTS.values()]
    docs.sort(key=lambda d: d["uploaded_at"], reverse=True)
    return {"count": len(docs), "documents": docs}


@app.delete("/documents/{doc_id}")
def delete_document(doc_id: str):
    record = DOCUMENTS.pop(doc_id, None)
    if record is None:
        raise HTTPException(status_code=404, detail="Document not found")
    Path(record["path"]).unlink(missing_ok=True)
    # Later: also remove this document's vectors from the vector store.
    return {"deleted": doc_id, "filename": record["filename"]}


@app.post("/chat")
def chat(req: ChatRequest):
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    # Placeholder until the RAG pipeline (rag.py) is built.
    return {
        "question": question,
        "answer": "RAG pipeline not connected yet. This is a placeholder response.",
        "sources": [],
    }


@app.post("/search")
def search_documents(request: SearchRequest):

    query = request.query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty"
        )

    if not 1 <= request.top_k <= 10:
        raise HTTPException(
            status_code=400,
            detail="top_k must be between 1 and 10"
        )

    results = search_chunks(
        query=query,
        n_results=request.top_k
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    matches = []

    for document, metadata, distance in zip(
        documents, metadatas, distances
    ):
        matches.append({
            "text": document,
            "filename": metadata["filename"],
            "document_id": metadata["document_id"],
            "chunk_index": metadata["chunk_index"],
            "distance": distance
        })

    return {
        "query": query,
        "total_results": len(matches),
        "results": matches
    }

@app.post("/ask")
def ask_ai(request: AskRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    if not 1 <= request.top_k <= 10:
        raise HTTPException(
            status_code=400,
            detail="top_k must be between 1 and 10"
        )

    # Step 1: Retrieve relevant document chunks
    results = search_chunks(
        query=question,
        n_results=request.top_k
    )

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    if not documents:
        return {
            "question": question,
            "answer": "No uploaded document information was found.",
            "sources": []
        }

    # Step 2: Prepare document context
    context_parts = []

    for index, (document, metadata) in enumerate(
        zip(documents, metadatas), start=1
    ):
        context_parts.append(
            f"""
Source {index}
Filename: {metadata['filename']}
Chunk: {metadata['chunk_index']}

Content:
{document}
"""
        )

    context = "\n".join(context_parts)

    # Step 3: Generate AI answer using Ollama
    try:
        answer = generate_answer(
            question=question,
            context=context
        )

    except RuntimeError as error:
        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    # Step 4: Return answer and sources
    sources = [
        {
            "filename": metadata["filename"],
            "document_id": metadata["document_id"],
            "chunk_index": metadata["chunk_index"]
        }
        for metadata in metadatas
    ]

    return {
        "question": question,
        "answer": answer,
        "sources": sources
    }
