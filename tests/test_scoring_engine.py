
from app.services.scoring_engine import SEOScoringEngine


def test_perfect_website_score():
    engine = SEOScoringEngine()

    result = engine.calculate_score({
        "pages": [{}],
        "issues": [],
        "total_pages": 1,
    })

    assert result["overall_score"] == 100.0
    assert result["grade"] == "Excellent"


def test_high_severity_issue_reduces_score():
    engine = SEOScoringEngine()

    result = engine.calculate_score({
        "pages": [{}],
        "issues": [
            {
                "category": "On-Page SEO",
                "issue_type": "Missing H1",
                "severity": "high",
            }
        ],
        "total_pages": 1,
    })

    assert result["overall_score"] < 100.0
    assert result["issue_counts"]["high"] == 1


def test_critical_issue_has_higher_penalty():
    engine = SEOScoringEngine()

    high_result = engine.calculate_score({
        "pages": [{}],
        "issues": [
            {
                "category": "On-Page SEO",
                "issue_type": "Missing H1",
                "severity": "high",
            }
        ],
        "total_pages": 1,
    })

    critical_result = engine.calculate_score({
        "pages": [{}],
        "issues": [
            {
                "category": "On-Page SEO",
                "issue_type": "HTTP Error",
                "severity": "critical",
            }
        ],
        "total_pages": 1,
    })

    assert (
        critical_result["overall_score"]
        < high_result["overall_score"]
    )


def test_crawlability_category():
    engine = SEOScoringEngine()

    result = engine.calculate_score({
        "pages": [{}],
        "issues": [
            {
                "category": "Technical SEO",
                "issue_type": "Broken Internal Link",
                "severity": "high",
            }
        ],
        "total_pages": 1,
    })

    assert (
        result["category_scores"]["crawlability"]["score"]
        < 100.0
    )

    assert (
        result["category_scores"]["technical"]["score"]
        == 100.0
    )


def test_multiple_pages_normalize_penalty():
    engine = SEOScoringEngine()

    one_page = engine.calculate_score({
        "pages": [{}],
        "issues": [
            {
                "category": "On-Page SEO",
                "issue_type": "Missing H1",
                "severity": "high",
            }
        ],
        "total_pages": 1,
    })

    two_pages = engine.calculate_score({
        "pages": [{}, {}],
        "issues": [
            {
                "category": "On-Page SEO",
                "issue_type": "Missing H1",
                "severity": "high",
            }
        ],
        "total_pages": 2,
    })

    assert (
        two_pages["category_scores"]["on_page"]["score"]
        > one_page["category_scores"]["on_page"]["score"]
    )


def test_empty_website_score():
    engine = SEOScoringEngine()

    result = engine.calculate_score({
        "pages": [],
        "issues": [],
        "total_pages": 0,
    })

    assert result["overall_score"] == 0.0
    assert result["grade"] == "Not Available"


def test_score_never_exceeds_limits():
    engine = SEOScoringEngine()

    result = engine.calculate_score({
        "pages": [{}],
        "issues": [
            {
                "category": "On-Page SEO",
                "issue_type": "Missing H1",
                "severity": "critical",
            }
            for _ in range(20)
        ],
        "total_pages": 1,
    })

    assert 0.0 <= result["overall_score"] <= 100.0


def test_issue_counts():
    engine = SEOScoringEngine()

    result = engine.calculate_score({
        "pages": [{}],
        "issues": [
            {
                "category": "On-Page SEO",
                "issue_type": "Missing H1",
                "severity": "high",
            },
            {
                "category": "Content SEO",
                "issue_type": "Missing H2",
                "severity": "low",
            },
            {
                "category": "Technical SEO",
                "issue_type": "Missing Viewport",
                "severity": "medium",
            },
        ],
        "total_pages": 1,
    })

    assert result["issue_counts"]["high"] == 1
    assert result["issue_counts"]["medium"] == 1
    assert result["issue_counts"]["low"] == 1
    assert result["issue_counts"]["total"] == 3
