import pytest
from tornado.httpclient import HTTPClientError


async def test_home_lists_lessons(jp_fetch):
    response = await jp_fetch("labs")
    body = response.body.decode()
    assert response.code == 200
    assert "From Console to Code" in body
    assert "/labs/lesson/00-console-to-code" in body
    assert "Your AWS credentials" in body


async def test_lesson_page_offers_both_notebooks(jp_fetch):
    response = await jp_fetch("labs", "lesson", "00-console-to-code")
    body = response.body.decode()
    assert response.code == 200
    assert "/lab/tree/lessons/00-console-to-code/python.ipynb" in body
    assert "/lab/tree/lessons/00-console-to-code/typescript.ipynb" in body
    assert "What you&#39;ll build" in body or "What you'll build" in body


async def test_unknown_lesson_is_404(jp_fetch):
    with pytest.raises(HTTPClientError) as error:
        await jp_fetch("labs", "lesson", "99-missing")
    assert error.value.code == 404


async def test_stylesheet_is_served(jp_fetch):
    response = await jp_fetch("labs", "static", "portal.css")
    assert response.code == 200
