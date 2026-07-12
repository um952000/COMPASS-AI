from qdrant_client.models import (
    Filter,
    FieldCondition,
    MatchValue,
)

from .embeddings import embed_text, client, COLLECTION


def search(query, user_id, top_k=5, source_id=None):
    """
    Search the Qdrant collection for the most relevant chunks
    belonging to a specific user.
    """

    # Convert the query into an embedding vector
    query_vector = embed_text(query)

    must_conditions = [
        {"key": "user_id", "match": {"value": user_id}}
    ]

    # If a specific source is selected, add it as an extra filter
    if source_id:
        must_conditions.append(
            {"key": "source_id", "match": {"value": str(source_id)}}
        )

    # Perform vector similarity search
    response = client.query_points(
        collection_name=COLLECTION,
        query=query_vector,
        limit=top_k,
        query_filter={"must": must_conditions},
    )

    # query_points() returns a QueryResponse object
    return response.points