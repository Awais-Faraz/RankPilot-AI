
from urllib.parse import urljoin, urlparse, urldefrag
import re

from bs4 import BeautifulSoup


class SEOAnalyzer:
    def __init__(self):
        self.issues = []

    def add_issue(
        self,
        category,
        issue_type,
        severity,
        description,
        page_url,
    ):
        self.issues.append({
            "category": category,
            "issue_type": issue_type,
            "severity": severity,
            "description": description,
            "page_url": page_url,
        })

    def get_issue_counts(self, issues):
        return {
            "critical_count": sum(
                issue["severity"] == "critical"
                for issue in issues
            ),
            "high_count": sum(
                issue["severity"] == "high"
                for issue in issues
            ),
            "medium_count": sum(
                issue["severity"] == "medium"
                for issue in issues
            ),
            "low_count": sum(
                issue["severity"] == "low"
                for issue in issues
            ),
        }

    def analyze_page(self, page):
        """Analyze one crawled webpage."""

        self.issues = []

        url = page.get("url", "")
        html = page.get("html", "")
        status_code = page.get("status_code", 0)

        if status_code >= 400:
            self.add_issue(
                "Technical SEO",
                "HTTP Error",
                "critical",
                f"Page returned HTTP status {status_code}.",
                url,
            )

        if not html:
            self.add_issue(
                "Technical SEO",
                "HTML Unavailable",
                "high",
                "HTML content could not be retrieved.",
                url,
            )

            return {
                "url": url,
                "status_code": status_code,
                "title": "",
                "meta_description": "",
                "h1": [],
                "h2": [],
                "h3": [],
                "canonical_url": "",
                "robots_noindex": False,
                "images_total": 0,
                "images_missing_alt": 0,
                "internal_links": [],
                "external_links": [],
                "internal_links_count": 0,
                "external_links_count": 0,
                "structured_data_count": 0,
                "issues": list(self.issues),
                **self.get_issue_counts(self.issues),
            }

        soup = BeautifulSoup(html, "html.parser")

        # 1. TITLE ANALYSIS

        title_tag = soup.find("title")

        title = (
            title_tag.get_text(strip=True)
            if title_tag else ""
        )

        if not title:
            self.add_issue(
                "On-Page SEO",
                "Missing Page Title",
                "high",
                "The page does not have a title tag.",
                url,
            )

        elif len(title) < 30:
            self.add_issue(
                "On-Page SEO",
                "Short Title",
                "medium",
                f"The title contains only {len(title)} characters.",
                url,
            )

        elif len(title) > 60:
            self.add_issue(
                "On-Page SEO",
                "Long Title",
                "low",
                f"The title contains {len(title)} characters.",
                url,
            )

        # 2. META DESCRIPTION ANALYSIS

        meta_description_tag = soup.find(
            "meta",
            attrs={"name": "description"},
        )

        meta_description = ""

        if meta_description_tag:
            meta_description = (
                meta_description_tag.get("content") or ""
            ).strip()

        if not meta_description:
            self.add_issue(
                "On-Page SEO",
                "Missing Meta Description",
                "medium",
                "The page does not have a meta description.",
                url,
            )

        elif len(meta_description) < 70:
            self.add_issue(
                "On-Page SEO",
                "Short Meta Description",
                "low",
                "The meta description is shorter than 70 characters.",
                url,
            )

        elif len(meta_description) > 160:
            self.add_issue(
                "On-Page SEO",
                "Long Meta Description",
                "low",
                "The meta description is longer than 160 characters.",
                url,
            )

        # 3. HEADING ANALYSIS

        h1 = [
            tag.get_text(strip=True)
            for tag in soup.find_all("h1")
        ]

        h2 = [
            tag.get_text(strip=True)
            for tag in soup.find_all("h2")
        ]

        h3 = [
            tag.get_text(strip=True)
            for tag in soup.find_all("h3")
        ]

        if len(h1) == 0:
            self.add_issue(
                "On-Page SEO",
                "Missing H1",
                "high",
                "The page does not contain an H1 heading.",
                url,
            )

        elif len(h1) > 1:
            self.add_issue(
                "On-Page SEO",
                "Multiple H1 Tags",
                "low",
                f"The page contains {len(h1)} H1 headings.",
                url,
            )

        if len(h2) == 0:
            self.add_issue(
                "Content SEO",
                "Missing H2",
                "low",
                "The page does not contain any H2 headings.",
                url,
            )

        # 4. IMAGE ALT ANALYSIS

        images = soup.find_all("img")

        images_total = len(images)

        images_missing_alt = sum(
            1
            for img in images
            if not img.has_attr("alt")
        )

        if images_missing_alt > 0:
            self.add_issue(
                "On-Page SEO",
                "Missing Image Alt Text",
                "medium",
                (
                    f"{images_missing_alt} out of {images_total} "
                    "images do not have an alt attribute."
                ),
                url,
            )

        # 5. CANONICAL ANALYSIS

        canonical_tags = []

        for tag in soup.find_all("link"):
            rel_value = tag.get("rel", [])

            if isinstance(rel_value, str):
                rel_value = rel_value.split()

            rel_values = [
                value.lower()
                for value in rel_value
            ]

            if "canonical" in rel_values:
                canonical_tags.append(tag)

        canonical_url = ""

        if len(canonical_tags) == 0:
            self.add_issue(
                "Technical SEO",
                "Missing Canonical",
                "low",
                "The page does not contain a canonical URL.",
                url,
            )

        elif len(canonical_tags) > 1:
            self.add_issue(
                "Technical SEO",
                "Multiple Canonical Tags",
                "high",
                "The page contains multiple canonical tags.",
                url,
            )

        else:
            canonical_value = (
                canonical_tags[0].get("href") or ""
            ).strip()

            if not canonical_value:
                self.add_issue(
                    "Technical SEO",
                    "Empty Canonical",
                    "medium",
                    "The canonical tag has no href value.",
                    url,
                )
            else:
                canonical_url = urljoin(
                    url,
                    canonical_value,
                )

        # 6. ROBOTS NOINDEX ANALYSIS

        robots_noindex = False

        for meta in soup.find_all("meta"):
            name = (
                meta.get("name") or ""
            ).strip().lower()

            if name in ("robots", "googlebot"):
                content = (
                    meta.get("content") or ""
                ).lower()

                directives = [
                    directive.strip()
                    for directive in re.split(r"[,\s]+", content)
                ]

                if "noindex" in directives:
                    robots_noindex = True

                    self.add_issue(
                        "Technical SEO",
                        "Noindex Directive",
                        "high",
                        "This page contains a noindex directive.",
                        url,
                    )
                    break

        # 7. VIEWPORT ANALYSIS

        viewport = soup.find(
            "meta",
            attrs={"name": "viewport"},
        )

        if not viewport:
            self.add_issue(
                "Technical SEO",
                "Missing Viewport",
                "medium",
                "The page does not have a viewport meta tag.",
                url,
            )

        # 8. HTML LANGUAGE ANALYSIS

        html_tag = soup.find("html")

        language = (
            html_tag.get("lang", "").strip()
            if html_tag else ""
        )

        if not language:
            self.add_issue(
                "Technical SEO",
                "Missing HTML Language",
                "low",
                "The HTML element does not define a language.",
                url,
            )

        # 9. OPEN GRAPH ANALYSIS

        og_title = soup.find(
            "meta",
            attrs={"property": "og:title"},
        )

        if not og_title:
            self.add_issue(
                "Content SEO",
                "Missing Open Graph Title",
                "low",
                "The page does not define an Open Graph title.",
                url,
            )

        # 10. STRUCTURED DATA ANALYSIS

        json_ld_scripts = soup.find_all(
            "script",
            attrs={"type": "application/ld+json"},
        )

        structured_data_count = len(json_ld_scripts)

        if structured_data_count == 0:
            self.add_issue(
                "Technical SEO",
                "Missing Structured Data",
                "low",
                "No JSON-LD structured data was found.",
                url,
            )

        # 11. INTERNAL AND EXTERNAL LINKS

        internal_links = []
        external_links = []

        page_domain = urlparse(url).hostname

        for link in soup.find_all("a", href=True):
            href = link.get("href", "").strip()

            if not href:
                continue

            if href.startswith(
                ("#", "mailto:", "tel:", "javascript:")
            ):
                continue

            absolute_url = urljoin(url, href)
            parsed_link = urlparse(absolute_url)

            if parsed_link.scheme not in ("http", "https"):
                continue

            link_domain = parsed_link.hostname

            if not link_domain:
                continue

            if link_domain.lower() == (page_domain or "").lower():
                internal_links.append(absolute_url)
            else:
                external_links.append(absolute_url)

        internal_links_count = len(internal_links)
        external_links_count = len(external_links)

        # 12. FINAL PAGE RESULT

        return {
            "url": url,
            "status_code": status_code,
            "title": title,
            "meta_description": meta_description,
            "h1": h1,
            "h2": h2,
            "h3": h3,
            "canonical_url": canonical_url,
            "robots_noindex": robots_noindex,
            "images_total": images_total,
            "images_missing_alt": images_missing_alt,
            "internal_links": internal_links,
            "external_links": external_links,
            "internal_links_count": internal_links_count,
            "external_links_count": external_links_count,
            "structured_data_count": structured_data_count,
            "issues": list(self.issues),
            **self.get_issue_counts(self.issues),
        }

    def analyze_crawl(self, crawl_result):
        """Analyze all crawled pages and detect broken internal links."""

        all_pages = crawl_result.get("pages", [])

        analyzed_pages = []
        all_issues = []

        for page in all_pages:
            result = self.analyze_page(page)

            analyzed_pages.append(result)
            all_issues.extend(result["issues"])

        # Build lookup of crawled URLs.

        crawled_urls = {}

        for page in all_pages:
            page_url = urldefrag(
                page.get("url", "")
            )[0]

            crawled_urls[page_url] = page

        # Detect broken internal links.

        for page in all_pages:
            source_url = page.get("url", "")
            html = page.get("html", "")

            if not html:
                continue

            soup = BeautifulSoup(html, "html.parser")

            source_domain = urlparse(source_url).hostname

            for link in soup.find_all("a", href=True):
                href = link.get("href", "").strip()

                if not href:
                    continue

                if href.startswith(
                    ("#", "mailto:", "tel:", "javascript:")
                ):
                    continue

                target_url = urljoin(source_url, href)
                target_url = urldefrag(target_url)[0]

                parsed_target = urlparse(target_url)

                if parsed_target.scheme not in ("http", "https"):
                    continue

                target_domain = parsed_target.hostname

                if (
                    not source_domain
                    or not target_domain
                    or source_domain.lower() != target_domain.lower()
                ):
                    continue

                target_page = crawled_urls.get(target_url)

                if (
                    target_page
                    and target_page.get("status_code", 0) >= 400
                ):
                    all_issues.append({
                        "category": "Technical SEO",
                        "issue_type": "Broken Internal Link",
                        "severity": "high",
                        "description": (
                            "Internal link points to a page "
                            f"returning HTTP "
                            f"{target_page.get('status_code')}."
                        ),
                        "page_url": source_url,
                    })

        return {
            "pages": analyzed_pages,
            "issues": all_issues,
            "total_pages": len(analyzed_pages),
            "total_issues": len(all_issues),
            **self.get_issue_counts(all_issues),
        }
