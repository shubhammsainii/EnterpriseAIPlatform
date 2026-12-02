
from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

_model = None


def get_model():
    global _model

    if _model is None:
        print("Loading embedding model...")
        _model = SentenceTransformer(MODEL_NAME)

    return _model


def generate_embeddings(text_chunks: list[str]):
    if not text_chunks:
        return []

    model = get_model()

    vectors = model.encode(
        text_chunks,
        normalize_embeddings=True
    )

    return vectors.tolist()
