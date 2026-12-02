
from app.services.seo_analyzer import SEOAnalyzer


def create_page(html):
    return {
        "url": "https://example.com/",
        "status_code": 200,
        "html": html,
    }


def test_missing_title():
    analyzer = SEOAnalyzer()

    result = analyzer.analyze_page(
        create_page("<html><body><h1>Hello</h1></body></html>")
    )

    assert any(
        issue["issue_type"] == "Missing Page Title"
        for issue in result["issues"]
    )


def test_missing_meta_description():
    analyzer = SEOAnalyzer()

    result = analyzer.analyze_page(
        create_page("<html><head><title>Test Page</title></head></html>")
    )

    assert any(
        issue["issue_type"] == "Missing Meta Description"
        for issue in result["issues"]
    )


def test_missing_h1():
    analyzer = SEOAnalyzer()

    result = analyzer.analyze_page(
        create_page(
            "<html><head><title>Test Page</title></head>"
            "<body><p>Hello</p></body></html>"
        )
    )

    assert any(
        issue["issue_type"] == "Missing H1"
        for issue in result["issues"]
    )


def test_missing_image_alt():
    analyzer = SEOAnalyzer()

    result = analyzer.analyze_page(
        create_page(
            '<html><body><img src="photo.jpg">'
            '</body></html>'
        )
    )

    assert result["images_total"] == 1
    assert result["images_missing_alt"] == 1


def test_heading_analysis():
    analyzer = SEOAnalyzer()

    result = analyzer.analyze_page(
        create_page(
            "<html><body>"
            "<h1>Main heading</h1>"
            "<h2>Section heading</h2>"
            "<h3>Subsection</h3>"
            "</body></html>"
        )
    )

    assert len(result["h1"]) == 1
    assert len(result["h2"]) == 1
    assert len(result["h3"]) == 1


def test_internal_external_links():
    analyzer = SEOAnalyzer()

    result = analyzer.analyze_page(
        create_page(
            '<html><body>'
            '<a href="/about">About</a>'
            '<a href="https://google.com">Google</a>'
            '</body></html>'
        )
    )

    assert len(result["internal_links"]) == 1
    assert len(result["external_links"]) == 1


def test_noindex_detection():
    analyzer = SEOAnalyzer()

    result = analyzer.analyze_page(
        create_page(
            '<html><head>'
            '<meta name="robots" content="noindex, follow">'
            '</head></html>'
        )
    )

    assert result["robots_noindex"] is True


def test_canonical_detection():
    analyzer = SEOAnalyzer()

    result = analyzer.analyze_page(
        create_page(
            '<html><head>'
            '<link rel="canonical" href="https://example.com/">'
            '</head></html>'
        )
    )

    assert result["canonical_url"] == "https://example.com/"


def test_broken_internal_link():
    analyzer = SEOAnalyzer()

    crawl_result = {
        "website": "https://example.com/",
        "pages": [
            {
                "url": "https://example.com/",
                "status_code": 200,
                "html": (
                    '<html><body>'
                    '<a href="https://example.com/broken">'
                    'Broken page</a>'
                    '</body></html>'
                ),
            },
            {
                "url": "https://example.com/broken",
                "status_code": 404,
                "html": "",
            },
        ],
    }

    result = analyzer.analyze_crawl(crawl_result)

    assert any(
        issue["issue_type"] == "Broken Internal Link"
        for issue in result["issues"]
    )
