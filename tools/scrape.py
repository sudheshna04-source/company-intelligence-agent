from __future__ import annotations

from typing import Dict, List
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
}

PAGE_HINTS = [
    "about",
    "company",
    "who-we-are",
    "our-story",
    "products",
    "product",
    "platform",
    "solutions",
    "services",
    "customers",
    "industries",
    "partners",
    "integrations",
    "api",
    "developer",
    "developers",
    "docs",
    "documentation",
    "engineering",
    "tech",
    "technology",
    "security",
    "careers",
    "jobs",
    "blog",
    "press",
    "news",
    "status",
    "help",
    "support",
    "contact",
]

def _normalize_url(url: str) -> str:
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    return url


def _same_domain(url_a: str, url_b: str) -> bool:
    return urlparse(url_a).netloc.replace("www.", "") == urlparse(url_b).netloc.replace("www.", "")


def _clean_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript", "svg", "img", "footer"]):
        tag.decompose()

    text = soup.get_text(separator=" ", strip=True)
    text = " ".join(text.split())
    return text


def _extract_candidate_links(base_url: str, html: str, max_links: int = 8) -> List[str]:
    soup = BeautifulSoup(html, "html.parser")
    found: List[str] = []
    seen = set()

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        full_url = urljoin(base_url, href)

        if not full_url.startswith(("http://", "https://")):
            continue
        if not _same_domain(base_url, full_url):
            continue

        lowered = full_url.lower()
        if any(hint in lowered for hint in PAGE_HINTS):
            if full_url not in seen:
                seen.add(full_url)
                found.append(full_url)

        if len(found) >= max_links:
            break

    return found


def _fetch_page(url: str, timeout: int = 15) -> Dict:
    try:
        response = requests.get(url, headers=HEADERS, timeout=timeout)
        response.raise_for_status()

        html = response.text
        text = _clean_text(html)

        soup = BeautifulSoup(html, "html.parser")
        title = soup.title.string.strip() if soup.title and soup.title.string else ""

        return {
            "url": url,
            "title": title,
            "status": response.status_code,
            "text": text[:12000],  # keep payload manageable
            "success": True,
            "error": None,
        }
    except Exception as e:
        return {
            "url": url,
            "title": "",
            "status": None,
            "text": "",
            "success": False,
            "error": str(e),
        }


def scrape_company_site(company_url: str) -> Dict:
    """
    Scrape a company website and return cleaned text from the homepage
    plus a few likely relevant internal pages.

    Args:
        company_url: The company website URL, such as 'https://stripe.com'
            or 'stripe.com'.

    Returns:
        A dictionary containing:
        - normalized_url: normalized homepage URL
        - domain: website domain
        - homepage: scraped homepage result
        - discovered_pages: list of scraped internal page results
        - combined_text: merged text across all successful pages
        - discovered_urls: list of internal URLs that were attempted

    Notes:
        This tool is intended for company research. It stays on the same domain
        and only follows a small number of likely useful links.
    """
    normalized_url = _normalize_url(company_url)
    homepage = _fetch_page(normalized_url)

    discovered_pages: List[Dict] = []
    discovered_urls: List[str] = []

    if homepage["success"]:
        candidate_links = _extract_candidate_links(normalized_url, requests.get(
            normalized_url, headers=HEADERS, timeout=15
        ).text)

        discovered_urls = candidate_links

        for link in candidate_links:
            page_result = _fetch_page(link)
            discovered_pages.append(page_result)

    successful_texts = []
    if homepage["success"] and homepage["text"]:
        successful_texts.append(f"[HOMEPAGE]\n{homepage['text']}")

    for page in discovered_pages:
        if page["success"] and page["text"]:
            label = page["title"] or page["url"]
            successful_texts.append(f"[PAGE: {label}]\n{page['text']}")

    combined_text = "\n\n".join(successful_texts)[:50000]

    return {
        "normalized_url": normalized_url,
        "domain": urlparse(normalized_url).netloc,
        "homepage": homepage,
        "discovered_pages": discovered_pages,
        "discovered_urls": discovered_urls,
        "combined_text": combined_text,
    }