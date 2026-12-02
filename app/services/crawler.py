
import ipaddress
import socket
import time
from collections import deque
from urllib.parse import urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from app.config import (
    DEFAULT_CRAWL_LIMIT,
    MAX_CRAWL_LIMIT,
    REQUEST_TIMEOUT,
    CRAWL_DELAY,
    MAX_RESPONSE_SIZE,
    MAX_REDIRECTS,
)


class CrawlerError(Exception):
    """Raised when website crawling cannot continue."""
    pass


class WebsiteCrawler:
    def __init__(self, max_pages=DEFAULT_CRAWL_LIMIT):
        self.max_pages = min(
            max(1, int(max_pages)),
            MAX_CRAWL_LIMIT
        )

        self.session = requests.Session()
        self.session.trust_env = False
        self.session.headers.update({
            "User-Agent": "RankPilotAI/1.0 (+SEO audit crawler)"
        })

        self.visited = set()
        self.results = []
        self.errors = []
        self.robot_parser = None
        self.domain = None
        self.last_request_time = 0

    def validate_url(self, url):
        """Validate URL and block private or unsafe destinations."""

        try:
            parsed = urlsplit(url)

            if parsed.scheme not in ("http", "https"):
                raise CrawlerError("Only HTTP and HTTPS URLs are allowed.")

            if not parsed.hostname:
                raise CrawlerError("Invalid website URL.")

            if parsed.username or parsed.password:
                raise CrawlerError("URLs containing credentials are blocked.")

            if parsed.port not in (None, 80, 443):
                raise CrawlerError("Custom ports are not allowed.")

            hostname = parsed.hostname

            if hostname.lower() == "localhost" or hostname.endswith(".local"):
                raise CrawlerError("Local network addresses are blocked.")

            try:
                addresses = {
                    ipaddress.ip_address(hostname.split("%")[0])
                }
            except ValueError:
                try:
                    addresses = {
                        ipaddress.ip_address(item[4][0].split("%")[0])
                        for item in socket.getaddrinfo(
                            hostname,
                            parsed.port or (443 if parsed.scheme == "https" else 80),
                            type=socket.SOCK_STREAM,
                        )
                    }
                except socket.gaierror:
                    raise CrawlerError("Website DNS resolution failed.")

            if not addresses:
                raise CrawlerError("No valid IP address found.")

            for address in addresses:
                if not address.is_global:
                    raise CrawlerError(
                        "Private or non-public IP addresses are blocked."
                    )

            return parsed

        except ValueError as exc:
            raise CrawlerError(f"Invalid URL: {exc}")

    def normalize_url(self, url):
        """Remove fragments and normalize website URLs."""

        parsed = urlsplit(url)

        path = parsed.path or "/"

        return urlunsplit((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            path,
            parsed.query,
            ""
        ))

    def is_internal_link(self, url):
        """Check whether a URL belongs to the target hostname."""

        parsed = urlsplit(url)

        if not parsed.hostname:
            return False

        return parsed.hostname.lower() == self.domain

    def safe_request(self, url):
        """Fetch a URL with redirect, IP and size restrictions."""

        current_url = url

        for redirect_count in range(MAX_REDIRECTS + 1):

            self.validate_url(current_url)

            wait_time = CRAWL_DELAY - (
                time.monotonic() - self.last_request_time
            )

            if wait_time > 0:
                time.sleep(wait_time)

            try:
                response = self.session.get(
                    current_url,
                    timeout=REQUEST_TIMEOUT,
                    allow_redirects=False,
                    stream=True,
                )

                self.last_request_time = time.monotonic()

                if response.is_redirect or response.is_permanent_redirect:
                    location = response.headers.get("Location")
                    response.close()

                    if not location:
                        raise CrawlerError("Redirect location missing.")

                    if redirect_count == MAX_REDIRECTS:
                        raise CrawlerError("Maximum redirects exceeded.")

                    current_url = urljoin(current_url, location)
                    continue

                if "Content-Length" in response.headers:
                    try:
                        declared_size = int(
                            response.headers["Content-Length"]
                        )
                    except ValueError:
                        response.close()
                        raise CrawlerError("Invalid response size.")

                    if declared_size > MAX_RESPONSE_SIZE:
                        response.close()
                        raise CrawlerError("Website response is too large.")

                content = bytearray()

                for chunk in response.iter_content(chunk_size=8192):
                    content.extend(chunk)

                    if len(content) > MAX_RESPONSE_SIZE:
                        response.close()
                        raise CrawlerError("Maximum download size exceeded.")

                result = {
                    "status_code": response.status_code,
                    "content_type": response.headers.get(
                        "Content-Type", ""
                    ),
                    "content": bytes(content),
                    "final_url": response.url,
                }

                response.close()
                return result

            except requests.RequestException as exc:
                raise CrawlerError(f"Website request failed: {exc}")

        raise CrawlerError("Unable to complete request.")

    def load_robots_txt(self, start_url):
        """Load and parse robots.txt."""

        robots_url = urljoin(start_url, "/robots.txt")

        try:
            response = self.safe_request(robots_url)

            parser = RobotFileParser()
            parser.set_url(robots_url)

            if response["status_code"] == 200:
                parser.parse(
                    response["content"].decode(
                        "utf-8", errors="replace"
                    ).splitlines()
                )
            else:
                # If robots.txt is unavailable, do not
                # assume that disallowed paths are safe.
                parser.parse(["User-agent: *", "Disallow: /"])

            self.robot_parser = parser

        except Exception as exc:
            self.errors.append({
                "url": robots_url,
                "error": f"Robots.txt could not be checked: {exc}"
            })

            # Fail closed when robots.txt cannot be checked.
            parser = RobotFileParser()
            parser.parse(["User-agent: *", "Disallow: /"])
            self.robot_parser = parser

    def is_allowed_by_robots(self, url):
        """Check robots.txt permissions."""

        if self.robot_parser is None:
            return False

        return self.robot_parser.can_fetch(
            "RankPilotAI",
            url
        )

    def extract_links(self, html, page_url):
        """Extract unique internal HTML links."""

        soup = BeautifulSoup(html, "html.parser")
        links = set()

        for anchor in soup.find_all("a", href=True):

            href = anchor["href"].strip()

            if not href:
                continue

            absolute_url = urljoin(page_url, href)
            normalized = self.normalize_url(absolute_url)

            if not self.is_internal_link(normalized):
                continue

            if urlsplit(normalized).scheme not in ("http", "https"):
                continue

            if not self.is_allowed_by_robots(normalized):
                continue

            links.add(normalized)

        return links

    def crawl_page(self, url):
        """Download and extract one HTML page."""

        response = self.safe_request(url)

        page = {
            "url": url,
            "final_url": response["final_url"],
            "status_code": response["status_code"],
            "content_type": response["content_type"],
            "html": "",
            "title": None,
            "links": [],
            "error": None,
        }

        if response["status_code"] >= 400:
            page["error"] = (
                f"HTTP error: {response['status_code']}"
            )
            return page

        if "text/html" not in response["content_type"].lower():
            page["error"] = "Not an HTML page."
            return page

        html = response["content"].decode(
            "utf-8",
            errors="replace"
        )

        page["html"] = html

        soup = BeautifulSoup(html, "html.parser")

        if soup.title:
            page["title"] = soup.title.get_text(
                strip=True
            )

        page["links"] = list(
            self.extract_links(html, page["final_url"])
        )

        return page

    def crawl(self, start_url):
        """Crawl a website up to the configured page limit."""

        start_url = start_url.strip()

        parsed = self.validate_url(start_url)

        start_url = self.normalize_url(start_url)
        self.domain = parsed.hostname.lower()

        self.visited = set()
        self.results = []
        self.errors = []
        self.last_request_time = 0

        self.load_robots_txt(start_url)

        if not self.is_allowed_by_robots(start_url):
            raise CrawlerError(
                "Robots.txt does not allow crawling this page."
            )

        queue = deque([start_url])
        queued = {start_url}

        while queue and len(self.results) < self.max_pages:

            current_url = queue.popleft()

            if current_url in self.visited:
                continue

            self.visited.add(current_url)

            try:
                page = self.crawl_page(current_url)
                self.results.append(page)

                if page["status_code"] == 200:
                    for link in page["links"]:

                        if (
                            link not in queued
                            and link not in self.visited
                            and len(queued) < self.max_pages * 10
                        ):
                            queue.append(link)
                            queued.add(link)

            except Exception as exc:
                self.errors.append({
                    "url": current_url,
                    "error": str(exc)
                })

        return {
            "website": start_url,
            "domain": self.domain,
            "total_pages": len(self.results),
            "pages": self.results,
            "errors": self.errors,
            "crawl_limit": self.max_pages,
            "success": len(self.results) > 0,
        }

    def close(self):
        """Close HTTP session."""
        self.session.close()
