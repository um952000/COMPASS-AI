from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer

_embedder = SentenceTransformer("all-MiniLM-L6-v2", device = "cpu")

client = QdrantClient(host="localhost", port=6333)
COLLECTION = "rag_chunks"
VECTOR_SIZE = 384  # Size of the embedding vector for "all-MiniLM-L6-v2"

def ensure_collection():
    """Ensure the Qdrant collection exists, creating it if necessary."""
    try:
        client.get_collection(COLLECTION)
    except Exception:
        client.recreate_collection(
            collection_name=COLLECTION,
            vectors_config=VectorParams(size=VECTOR_SIZE, distance=Distance.COSINE),
        )

def embed_text(text: str) -> list[float]:
    """Generate an embedding for the given text using the SentenceTransformer model."""
    return _embedder.encode(text).tolist()

def embed_and_store(source, chunk_dicts):
    from ingestion.models import Chunk
    ensure_collection()
    points = [] #used to store the points to be inserted into Qdrant
    for i, c in enumerate(chunk_dicts):
        chunk = Chunk.objects.create(
            source=source,
            text=c["text"],
            chunk_index=i,
            content_type=c.get("content_type", "text"),
            timestamp_start=c.get("timestamp_start"),
            timestamp_end=c.get("timestamp_end"),
            page_number=c.get("page_number"),
        )
        vector = embed_text(c["text"])
        points.append(PointStruct(
            id=str(chunk.id),
            vector=vector,
            payload={
                "source_id": str(source.id),
                "user_id": source.user_id,
                "source_type": source.source_type,
                "title": source.title,
                "url": source.url,
                "text": c["text"],
                "chunk_index": i,
                "content_type": c.get("content_type", "text"),
                "timestamp_start": c.get("timestamp_start"),
                "timestamp_end": c.get("timestamp_end"),
                "page_number": c.get("page_number"),
            },
        ))
    if points:
        client.upsert(
            collection_name=COLLECTION,
            points=points,
        )    