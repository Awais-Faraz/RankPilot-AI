
from app.config import SEO_SCORE_WEIGHTS


class SEOScoringEngine:
    """
    Calculates a transparent SEO diagnostic score.

    The score is based on detected SEO issues.
    It is not a Google ranking score.
    """

    SEVERITY_PENALTIES = {
        "critical": 25,
        "high": 12,
        "medium": 6,
        "low": 2,
    }

    CRAWLABILITY_ISSUES = {
        "HTTP Error",
        "HTML Unavailable",
        "Broken Internal Link",
        "Noindex Directive",
    }

    CATEGORY_NAMES = {
        "on_page": "On-Page SEO",
        "technical": "Technical SEO",
        "crawlability": "Crawlability",
        "content": "Content SEO",
    }

    def __init__(self):
        self.weights = SEO_SCORE_WEIGHTS

        if sum(self.weights.values()) != 100:
            raise ValueError(
                "SEO score weights must add up to 100."
            )

    def get_category_key(self, issue):
        """Map an analyzer issue to a scoring category."""

        issue_type = issue.get("issue_type", "")
        category = issue.get("category", "")

        if issue_type in self.CRAWLABILITY_ISSUES:
            return "crawlability"

        if category == "On-Page SEO":
            return "on_page"

        if category == "Content SEO":
            return "content"

        if category == "Technical SEO":
            return "technical"

        # Unknown issue categories are not silently
        # assigned to an unrelated scoring category.
        return None

    def calculate_category_score(
        self,
        issues,
        page_count,
        category_key,
    ):
        """Calculate one category score."""

        if page_count <= 0:
            return 0.0

        penalty = 0

        for issue in issues:
            if self.get_category_key(issue) != category_key:
                continue

            severity = issue.get("severity", "").lower()

            penalty += self.SEVERITY_PENALTIES.get(
                severity,
                0,
            )

        normalized_penalty = penalty / page_count

        score = max(
            0.0,
            100.0 - normalized_penalty,
        )

        return round(score, 2)

    def get_grade(self, score):
        """Convert numeric score into a readable grade."""

        if score >= 90:
            return "Excellent"

        if score >= 80:
            return "Very Good"

        if score >= 70:
            return "Good"

        if score >= 50:
            return "Needs Improvement"

        return "Poor"

    def calculate_score(self, analysis_result):
        """
        Calculate the complete website SEO score.

        Expected input:
        {
            "pages": [...],
            "issues": [...],
            "total_pages": 10
        }
        """

        pages = analysis_result.get("pages", [])
        issues = analysis_result.get("issues", [])

        page_count = analysis_result.get(
            "total_pages",
            len(pages),
        )

        if page_count <= 0:
            return {
                "overall_score": 0.0,
                "grade": "Not Available",
                "category_scores": {
                    key: {
                        "score": 0.0,
                        "weight": self.weights[key],
                    }
                    for key in self.CATEGORY_NAMES
                },
                "issue_counts": {
                    "critical": 0,
                    "high": 0,
                    "medium": 0,
                    "low": 0,
                    "total": 0,
                },
                "pages_analyzed": 0,
                "scoring_method": (
                    "Severity-based normalized diagnostic scoring."
                ),
            }

        category_scores = {}

        for category_key in self.CATEGORY_NAMES:
            score = self.calculate_category_score(
                issues=issues,
                page_count=page_count,
                category_key=category_key,
            )

            category_scores[category_key] = {
                "score": score,
                "weight": self.weights[category_key],
            }

        # Weighted overall score.

        overall_score = sum(
            category_scores[key]["score"]
            * category_scores[key]["weight"]
            / 100
            for key in category_scores
        )

        overall_score = round(
            max(0.0, min(100.0, overall_score)),
            2,
        )

        # Count issue severities.

        issue_counts = {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
        }

        for issue in issues:
            severity = issue.get("severity", "").lower()

            if severity in issue_counts:
                issue_counts[severity] += 1

        issue_counts["total"] = len(issues)

        return {
            "overall_score": overall_score,
            "grade": self.get_grade(overall_score),
            "category_scores": category_scores,
            "issue_counts": issue_counts,
            "pages_analyzed": page_count,
            "scoring_method": (
                "Severity-based normalized diagnostic scoring."
            ),
        }
