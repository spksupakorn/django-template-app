from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from common.pagination import DefaultPagination


class FakePage:
    def __init__(self, number, items):
        self.number = number
        self.paginator = type("P", (), {"count": len(items), "num_pages": 3})()


def test_paginated_response_shape():
    p = DefaultPagination()
    p.page = FakePage(1, [{"id": 1}])
    # Wrap in a DRF Request so get_page_size() can read `query_params`
    # (a raw WSGIRequest has none; production always supplies a DRF Request).
    p.request = Request(APIRequestFactory().get("/?page=1&size=1"))
    resp = p.get_paginated_response([{"id": 1}])
    assert resp.data == {
        "page": 1,
        "size": 1,
        "count": 1,
        "total_pages": 3,
        "results": [{"id": 1}],
    }
