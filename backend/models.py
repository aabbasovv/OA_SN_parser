from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text

from backend.database import Base


class Author(Base):
    __tablename__ = "authors"

    id = Column(Integer, primary_key=True, autoincrement=True)
    openalex_id = Column(String(64), unique=True, index=True)
    display_name = Column(String(512))
    orcid = Column(String(128))
    works_count = Column(Integer)
    cited_by_count = Column(Integer)
    h_index = Column(Integer)
    i10_index = Column(Integer)
    institutions = Column(Text)
    openalex_url = Column(String(512))
    works_api_url = Column(String(512))
    search_query = Column(String(512))
    search_type = Column(String(64))
    saved_at = Column(DateTime, default=datetime.now(timezone.utc))


class Work(Base):
    __tablename__ = "works"

    id = Column(Integer, primary_key=True, autoincrement=True)
    openalex_id = Column(String(64), unique=True, index=True)
    title = Column(Text)
    doi = Column(String(256))
    publication_year = Column(Integer)
    publication_date = Column(String(32))
    type = Column(String(64))
    cited_by_count = Column(Integer)
    authors = Column(Text)
    source = Column(String(512))
    is_oa = Column(Boolean)
    oa_status = Column(String(64))
    landing_page_url = Column(String(512))
    pdf_url = Column(String(512))
    openalex_url = Column(String(512))
    search_query = Column(String(512))
    search_type = Column(String(64))
    saved_at = Column(DateTime, default=datetime.now(timezone.utc))
