from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from backend.models import Author, Work


def save_author_results(
    session: Session,
    records: list[dict[str, Any]],
    *,
    search_query: str,
    search_type: str,
) -> int:
    if not records:
        return 0

    saved_at = datetime.now(timezone.utc)

    for record in records:
        data = {
            "openalex_id": record["openalex_id"],
            "display_name": record.get("display_name"),
            "orcid": record.get("orcid"),
            "works_count": record.get("works_count"),
            "cited_by_count": record.get("cited_by_count"),
            "h_index": record.get("h_index"),
            "i10_index": record.get("i10_index"),
            "institutions": record.get("institutions"),
            "openalex_url": record.get("openalex_url"),
            "works_api_url": record.get("works_api_url"),
            "search_query": search_query,
            "search_type": search_type,
            "saved_at": saved_at,
        }

        existing = session.query(Author).filter_by(openalex_id=data["openalex_id"]).first()
        if existing:
            for key, value in data.items():
                if key != "openalex_id":
                    setattr(existing, key, value)
        else:
            session.add(Author(**data))

    session.commit()
    return len(records)


def save_work_results(
    session: Session,
    records: list[dict[str, Any]],
    *,
    search_query: str,
    search_type: str,
) -> int:
    if not records:
        return 0

    saved_at = datetime.now(timezone.utc)

    for record in records:
        data = {
            "openalex_id": record["openalex_id"],
            "title": record.get("title"),
            "doi": record.get("doi"),
            "publication_year": record.get("publication_year"),
            "publication_date": record.get("publication_date"),
            "type": record.get("type"),
            "cited_by_count": record.get("cited_by_count"),
            "authors": record.get("authors"),
            "source": record.get("source"),
            "is_oa": record.get("is_oa"),
            "oa_status": record.get("oa_status"),
            "landing_page_url": record.get("landing_page_url"),
            "pdf_url": record.get("pdf_url"),
            "openalex_url": record.get("openalex_url"),
            "search_query": search_query,
            "search_type": search_type,
            "saved_at": saved_at,
        }

        existing = session.query(Work).filter_by(openalex_id=data["openalex_id"]).first()
        if existing:
            for key, value in data.items():
                if key != "openalex_id":
                    setattr(existing, key, value)
        else:
            session.add(Work(**data))

    session.commit()
    return len(records)
