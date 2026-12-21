from pydantic import BaseModel


# Represents a point retrieved from the Vector Database.
# We only need the chunk_id to retrieve the original text from MongoDB,
# asset_id to identify its source asset, and score to measure similarity.
class RetrievedPoint(BaseModel):
    chunk_id: str
    asset_id: str
    score: float 