
from app.services.crawler import WebsiteCrawler, CrawlerError


def test_url_normalization():
    crawler = WebsiteCrawler()

    result = crawler.normalize_url(
        "https://example.com/page#section"
    )

    assert result == "https://example.com/page"

    crawler.close()


def test_internal_link():
    crawler = WebsiteCrawler()
    crawler.domain = "example.com"

    assert crawler.is_internal_link(
        "https://example.com/about"
    )

    assert not crawler.is_internal_link(
        "https://google.com"
    )

    crawler.close()


def test_private_ip_blocked():
    crawler = WebsiteCrawler()

    try:
        try:
            crawler.validate_url("http://127.0.0.1")
            assert False, "Private IP should be blocked"
        except CrawlerError:
            assert True

    finally:
        crawler.close()


def test_crawl_limit():
    crawler = WebsiteCrawler(max_pages=100)

    assert crawler.max_pages == 50

    crawler.close()
