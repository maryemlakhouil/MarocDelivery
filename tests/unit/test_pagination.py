import pytest

from app.common.pagination import PaginationParams, build_page


def test_decalage_de_la_requete():
    assert PaginationParams(page=1, size=10).offset == 0
    assert PaginationParams(page=3, size=10).offset == 20


@pytest.mark.parametrize(
    "total, pages",
    [(0, 0), (1, 1), (10, 1), (11, 2), (25, 3)],
)
def test_nombre_de_pages(total, pages):
    assert build_page([], total, PaginationParams(page=1, size=10))["pages"] == pages


def test_reponse_paginee():
    page = build_page(["a", "b"], 25, PaginationParams(page=2, size=2))
    assert page == {"items": ["a", "b"], "total": 25, "page": 2, "size": 2, "pages": 13}