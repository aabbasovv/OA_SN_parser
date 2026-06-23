from __future__ import annotations

import os
from enum import Enum
from pathlib import Path
from typing import Any
from urllib.parse import quote

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

BASE_URL = "https://api.openalex.org"
DEFAULT_PER_PAGE = 25
MAX_PER_PAGE = 100

AUTHOR_SELECT = (
    "id,orcid,display_name,works_count,cited_by_count,"
    "last_known_institutions,summary_stats,works_api_url"
)
WORK_SELECT = (
    "id,doi,title,display_name,publication_year,publication_date,"
    "type,cited_by_count,authorships,primary_location,open_access"
)


class SearchMode(str, Enum):
    AUTHOR_NAME = "author_name"
    AUTHOR_ORCID = "author_orcid"
    PAPER_TITLE = "paper_title"
    PAPER_DOI = "paper_doi"


class OpenAlexError(Exception):
    """Raised when the OpenAlex API returns an error response."""


def _normalize_orcid(value: str) -> str:
    value = value.strip()
    if value.startswith("https://orcid.org/"):
        return value
    if value.startswith("http://orcid.org/"):
        return "https://orcid.org/" + value.removeprefix("http://orcid.org/")
    return f"https://orcid.org/{value.lstrip('/')}"


def _normalize_doi(value: str) -> str:
    value = value.strip()
    if value.startswith("https://doi.org/"):
        return value
    if value.startswith("http://doi.org/"):
        return "https://doi.org/" + value.removeprefix("http://doi.org/")
    if value.lower().startswith("doi:"):
        value = value[4:].strip()
    return f"https://doi.org/{value.lstrip('/')}"


def _request(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    api_key = os.getenv("OPENALEX_API_KEY")
    if not api_key:
        raise OpenAlexError("OPENALEX_API_KEY is not set. Add it to .env.")

    query = dict(params or {})
    query["api_key"] = api_key

    response = httpx.get(f"{BASE_URL}{path}", params=query, timeout=30.0)

    if response.status_code == 429:
        raise OpenAlexError("OpenAlex rate limit exceeded. Retry later.")
    if response.status_code >= 400:
        detail = response.text.strip() or response.reason_phrase
        raise OpenAlexError(f"OpenAlex request failed ({response.status_code}): {detail}")

    return response.json()


def search_by_author_name(
    name: str,
    *,
    per_page: int = DEFAULT_PER_PAGE,
    page: int = 1,
) -> dict[str, Any]:
    value = name.strip()
    if not value:
        raise OpenAlexError("Author name is required.")

    return _request(
        "/authors",
        {
            "search": value,
            "per_page": min(per_page, MAX_PER_PAGE),
            "page": page,
            "sort": "works_count:desc",
            "select": AUTHOR_SELECT,
        },
    )


def search_by_author_orcid(orcid: str) -> dict[str, Any]:
    value = orcid.strip()
    if not value:
        raise OpenAlexError("ORCID is required.")

    try:
        author = _request(
            f"/authors/{quote(_normalize_orcid(value), safe='')}",
            {"select": AUTHOR_SELECT},
        )
    except OpenAlexError as exc:
        if "404" in str(exc):
            return {"meta": {"count": 0, "page": 1, "per_page": 1}, "results": []}
        raise

    return {"meta": {"count": 1, "page": 1, "per_page": 1}, "results": [author]}


def search_by_paper_title(
    title: str,
    *,
    per_page: int = DEFAULT_PER_PAGE,
    page: int = 1,
) -> dict[str, Any]:
    value = title.strip()
    if not value:
        raise OpenAlexError("Paper title is required.")

    return _request(
        "/works",
        {
            "search": value,
            "per_page": min(per_page, MAX_PER_PAGE),
            "page": page,
            "select": WORK_SELECT,
        },
    )


def search_by_paper_doi(doi: str) -> dict[str, Any]:
    value = doi.strip()
    if not value:
        raise OpenAlexError("DOI is required.")

    try:
        work = _request(
            f"/works/{quote(_normalize_doi(value), safe='')}",
            {"select": WORK_SELECT},
        )
    except OpenAlexError as exc:
        if "404" in str(exc):
            return {"meta": {"count": 0, "page": 1, "per_page": 1}, "results": []}
        raise

    return {"meta": {"count": 1, "page": 1, "per_page": 1}, "results": [work]}


def search(
    mode: SearchMode,
    query: str,
    *,
    per_page: int = DEFAULT_PER_PAGE,
    page: int = 1,
) -> dict[str, Any]:
    if mode is SearchMode.AUTHOR_NAME:
        return search_by_author_name(query, per_page=per_page, page=page)
    if mode is SearchMode.AUTHOR_ORCID:
        return search_by_author_orcid(query)
    if mode is SearchMode.PAPER_TITLE:
        return search_by_paper_title(query, per_page=per_page, page=page)
    return search_by_paper_doi(query)


def authors_to_records(authors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    records = []
    for author in authors:
        stats = author.get("summary_stats") or {}
        institutions = author.get("last_known_institutions") or []
        inst_names = [
            item.get("display_name", "")
            for item in institutions
            if item.get("display_name")
        ]

        author_id = author.get("id", "")
        if author_id.startswith("https://openalex.org/"):
            author_id = author_id.rsplit("/", 1)[-1]

        records.append(
            {
                "openalex_id": author_id,
                "display_name": author.get("display_name"),
                "orcid": author.get("orcid"),
                "works_count": author.get("works_count"),
                "cited_by_count": author.get("cited_by_count"),
                "h_index": stats.get("h_index"),
                "i10_index": stats.get("i10_index"),
                "institutions": "; ".join(inst_names),
                "openalex_url": author.get("id"),
                "works_api_url": author.get("works_api_url"),
            }
        )
    return records


def works_to_records(works: list[dict[str, Any]]) -> list[dict[str, Any]]:
    records = []
    for work in works:
        open_access = work.get("open_access") or {}
        location = work.get("primary_location") or {}
        source = location.get("source") or {}

        author_names = []
        for authorship in work.get("authorships") or []:
            name = (authorship.get("author") or {}).get("display_name")
            if name:
                author_names.append(name)

        work_id = work.get("id", "")
        if work_id.startswith("https://openalex.org/"):
            work_id = work_id.rsplit("/", 1)[-1]

        records.append(
            {
                "openalex_id": work_id,
                "title": work.get("title") or work.get("display_name"),
                "doi": work.get("doi"),
                "publication_year": work.get("publication_year"),
                "publication_date": work.get("publication_date"),
                "type": work.get("type"),
                "cited_by_count": work.get("cited_by_count"),
                "authors": "; ".join(author_names),
                "source": source.get("display_name") or "",
                "is_oa": open_access.get("is_oa"),
                "oa_status": open_access.get("oa_status"),
                "landing_page_url": location.get("landing_page_url") or "",
                "pdf_url": location.get("pdf_url") or "",
                "openalex_url": work.get("id"),
            }
        )
    return records
