from backend.document_processor import chunk_text
from backend.vector_store import add_chunks, search_chunks

sample_text = """
Artificial intelligence helps organizations process information.
Retrieval augmented generation combines document search with language models.
Vector databases store numerical representations of text.
FastAPI is used to build Python APIs.
"""

# Split text into chunks
chunks = chunk_text(sample_text, chunk_size=100, overlap=20)

# Store chunks in ChromaDB
document_id = "test_document_001"

stored = add_chunks(
    document_id=document_id,
    filename="test_document.txt",
    chunks=chunks
)

print("\nChunks stored:", stored)

# Search the vector database
results = search_chunks("What is retrieval augmented generation?", n_results=3)

print("\nSEARCH RESULTS:")

for document in results["documents"][0]:
    print("\n", document)