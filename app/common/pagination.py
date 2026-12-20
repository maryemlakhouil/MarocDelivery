import math
from typing import Generic, TypeVar

from fastapi import Query
from pydantic import BaseModel
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

T = TypeVar("T")


class PaginationParams:

    def __init__(self,page: int = Query(1, ge=1, description="Numéro de page (à partir de 1)"),size: int = Query(10, ge=1, le=100, description="Éléments par page (max 100)"),):
        self.page = page
        self.size = size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size


class Page(BaseModel, Generic[T]):

    items: list[T]
    total: int
    page: int
    size: int
    pages: int


def execute_paginated(db: Session, requete: Select, params: PaginationParams) -> tuple[list, int]:
    total = db.scalar(select(func.count()).select_from(requete.order_by(None).subquery())) or 0
    items = list(db.scalars(requete.offset(params.offset).limit(params.size)))
    return items, total


def build_page(items: list, total: int, params: PaginationParams) -> dict:
    return {
        "items": items,
        "total": total,
        "page": params.page,
        "size": params.size,
        "pages": math.ceil(total / params.size),
    }