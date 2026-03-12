from sqlalchemy import text
from sqlalchemy.orm import Session


def search_chunks(db: Session, query_embedding: list[float], top_k: int) -> list[dict]:
    sql = text(
        """
        SELECT c.id as chunk_id,
               c.document_id,
               c.chunk_index,
               c.page_number,
               c.content,
               d.title,
               d.source_filename,
               (c.embedding <=> CAST(:embedding AS vector)) AS distance
        FROM chunks c
        JOIN documents d ON d.id = c.document_id
        ORDER BY c.embedding <=> CAST(:embedding AS vector)
        LIMIT :top_k
        """
    )
    rows = db.execute(sql, {"embedding": query_embedding, "top_k": top_k}).mappings().all()
    return [dict(r) for r in rows]
