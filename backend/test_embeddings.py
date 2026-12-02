
from backend.document_processor import chunk_text
from backend.embeddings import generate_embeddings


sample_text = """
Artificial intelligence helps organizations process information.
Retrieval augmented generation combines document search
with large language models to generate grounded answers.
Vector databases store numerical representations of text.
"""

# Step 1: Split text
chunks = chunk_text(
    sample_text,
    chunk_size=100,
    overlap=20
)

print("\nTEXT CHUNKS:")
for index, chunk in enumerate(chunks):
    print(f"\nChunk {index + 1}:")
    print(chunk)

# Step 2: Generate embeddings
vectors = generate_embeddings(chunks)

print("\nEMBEDDING RESULTS:")
print("Total chunks:", len(chunks))
print("Total vectors:", len(vectors))

if vectors:
    print("Vector dimensions:", len(vectors[0]))
    print("First vector sample:", vectors[0][:5])
