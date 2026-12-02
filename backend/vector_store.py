
import chromadb
from backend.embeddings import generate_embeddings

DB_DIR = "chroma_db"

client = chromadb.PersistentClient(path=DB_DIR)

collection = client.get_or_create_collection(
    name="enterprise_documents",
    metadata={"hnsw:space": "cosine"}
)


def add_chunks(document_id: str, filename: str, chunks: list[str]):
    if not chunks:
        return 0

    embeddings = generate_embeddings(chunks)

    ids = [
        f"{document_id}_{i}"
        for i in range(len(chunks))
    ]

    metadatas = [
        {
            "document_id": document_id,
            "filename": filename,
            "chunk_index": i
        }
        for i in range(len(chunks))
    ]

    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return len(chunks)


def search_chunks(query: str, n_results: int = 3):
    query_embedding = generate_embeddings([query])[0]

    total_documents = collection.count()

    if total_documents == 0:
        return {
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]]
        }

    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, total_documents)
    )

    return result
