from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, model_validator

from backend.database import SessionLocal, init_db
from backend.services.openalex import (
    OpenAlexError,
    SearchMode,
    authors_to_records,
    search as openalex_search,
    works_to_records,
)
from backend.services.storage import save_author_results, save_work_results

SEARCH_MODES: dict[tuple[str, str], SearchMode] = {
    ("author", "name"): SearchMode.AUTHOR_NAME,
    ("author", "orcid"): SearchMode.AUTHOR_ORCID,
    ("paper", "title"): SearchMode.PAPER_TITLE,
    ("paper", "doi"): SearchMode.PAPER_DOI,
}

@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="OpenAlex Parser API", version="1.0.0", lifespan=lifespan)


class SearchRequest(BaseModel):
    entity_type: Literal["author", "paper"]
    identifier_type: Literal["name", "orcid", "title", "doi"]
    query: str = Field(min_length=1)
    per_page: int = Field(default=25, ge=1, le=100)
    page: int = Field(default=1, ge=1)

    @model_validator(mode="after")
    def validate_search_combination(self) -> SearchRequest:
        if (self.entity_type, self.identifier_type) not in SEARCH_MODES:
            raise ValueError(
                f"Invalid search combination: {self.entity_type} + {self.identifier_type}"
            )
        return self


class SearchResponse(BaseModel):
    entity_type: Literal["author", "paper"]
    count: int
    results: list[dict[str, Any]]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/search", response_model=SearchResponse)
def search(request: SearchRequest) -> SearchResponse:
    mode = SEARCH_MODES[(request.entity_type, request.identifier_type)]

    try:
        payload = openalex_search(
            mode,
            request.query.strip(),
            per_page=request.per_page,
            page=request.page,
        )
        raw_results = payload.get("results", [])
        if mode in (SearchMode.AUTHOR_NAME, SearchMode.AUTHOR_ORCID):
            results = authors_to_records(raw_results)
        else:
            results = works_to_records(raw_results)
    except OpenAlexError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    search_type = f"{request.entity_type}_{request.identifier_type}"
    with SessionLocal() as session:
        if request.entity_type == "author":
            save_author_results(
                session,
                results,
                search_query=request.query.strip(),
                search_type=search_type,
            )
        else:
            save_work_results(
                session,
                results,
                search_query=request.query.strip(),
                search_type=search_type,
            )

    return SearchResponse(
        entity_type=request.entity_type,
        count=payload.get("meta", {}).get("count", len(results)),
        results=results,
    )
