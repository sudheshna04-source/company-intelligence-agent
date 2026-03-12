from __future__ import annotations

import re
from typing import Any, Dict, List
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

TECH_RULES = {
    "frontend_web": [
        {"name": "Next.js", "patterns": [r"__NEXT_DATA__", r"/_next/", r"next\.js"], "confidence": "high"},
        {"name": "Nuxt.js", "patterns": [r"__NUXT__", r"/_nuxt/"], "confidence": "high"},
        {"name": "React", "patterns": [r"react", r"react-dom"], "confidence": "medium"},
        {"name": "Vue.js", "patterns": [r"vue", r"vuex"], "confidence": "medium"},
        {"name": "Angular", "patterns": [r"ng-version", r"angular"], "confidence": "medium"},
    ],
    "cdn_edge": [
        {"name": "Cloudflare", "patterns": [r"cloudflare", r"cf-ray", r"cf-cache-status"], "confidence": "high"},
        {"name": "Akamai", "patterns": [r"akamai"], "confidence": "medium"},
        {"name": "Fastly", "patterns": [r"fastly"], "confidence": "medium"},
        {"name": "CloudFront", "patterns": [r"cloudfront"], "confidence": "medium"},
        {"name": "Vercel", "patterns": [r"vercel"], "confidence": "high"},
        {"name": "Netlify", "patterns": [r"netlify"], "confidence": "high"},
    ],
    "analytics_marketing": [
        {"name": "Google Tag Manager", "patterns": [r"googletagmanager", r"gtm\.js"], "confidence": "high"},
        {"name": "Google Analytics", "patterns": [r"google-analytics", r"gtag"], "confidence": "high"},
        {"name": "Segment", "patterns": [r"segment\.com", r"segmentio"], "confidence": "high"},
        {"name": "Mixpanel", "patterns": [r"mixpanel"], "confidence": "high"},
        {"name": "HubSpot", "patterns": [r"hubspot"], "confidence": "high"},
    ],
    "support_crm": [
        {"name": "Intercom", "patterns": [r"intercom"], "confidence": "high"},
        {"name": "Zendesk", "patterns": [r"zendesk"], "confidence": "high"},
        {"name": "Salesforce", "patterns": [r"salesforce"], "confidence": "medium"},
    ],
    "payments_fintech": [
        {"name": "Stripe", "patterns": [r"stripe"], "confidence": "medium"},
        {"name": "Adyen", "patterns": [r"adyen"], "confidence": "medium"},
        {"name": "Plaid", "patterns": [r"plaid"], "confidence": "medium"},
    ],
    "observability_security": [
        {"name": "Datadog", "patterns": [r"datadog"], "confidence": "high"},
        {"name": "Sentry", "patterns": [r"sentry"], "confidence": "high"},
        {"name": "New Relic", "patterns": [r"newrelic"], "confidence": "high"},
        {"name": "Cloudflare Turnstile", "patterns": [r"turnstile"], "confidence": "high"},
        {"name": "reCAPTCHA", "patterns": [r"recaptcha"], "confidence": "high"},
    ],
    "api_docs": [
        {"name": "OpenAPI / Swagger", "patterns": [r"swagger", r"openapi"], "confidence": "high"},
        {"name": "Postman", "patterns": [r"postman"], "confidence": "medium"},
        {"name": "GraphQL", "patterns": [r"graphql"], "confidence": "high"},
    ],
}


def _normalize_url(url: str) -> str:
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    return url


def _fetch(url: str, timeout: int = 15) -> requests.Response:
    response = requests.get(url, headers=HEADERS, timeout=timeout)
    response.raise_for_status()
    return response


def _same_domain(url_a: str, url_b: str) -> bool:
    return urlparse(url_a).netloc.replace("www.", "") == urlparse(url_b).netloc.replace("www.", "")


def _extract_links(base_url: str, html: str) -> List[str]:
    soup = BeautifulSoup(html, "html.parser")
    links: List[str] = []
    seen = set()

    for a in soup.find_all("a", href=True):
        full_url = urljoin(base_url, a["href"].strip())
        if not full_url.startswith(("http://", "https://")):
            continue
        if not _same_domain(base_url, full_url):
            continue
        if full_url not in seen:
            seen.add(full_url)
            links.append(full_url)

    return links


def _find_candidate_docs_links(base_url: str, html: str, max_links: int = 6) -> List[str]:
    hints = [
        "developer",
        "developers",
        "docs",
        "documentation",
        "api",
        "engineering",
        "tech",
        "security",
        "status",
        "help",
        "support",
    ]
    all_links = _extract_links(base_url, html)
    candidates = [link for link in all_links if any(hint in link.lower() for hint in hints)]
    return candidates[:max_links]


def _search_patterns(text: str, category: str) -> List[Dict[str, str]]:
    hits = []
    seen = set()

    for rule in TECH_RULES.get(category, []):
        for pattern in rule["patterns"]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                key = (rule["name"], category)
                if key not in seen:
                    seen.add(key)
                    snippet_start = max(0, match.start() - 60)
                    snippet_end = min(len(text), match.end() + 60)
                    snippet = text[snippet_start:snippet_end].strip().replace("\n", " ")
                    hits.append(
                        {
                            "value": rule["name"],
                            "confidence": rule["confidence"],
                            "evidence": snippet,
                        }
                    )
                break

    return hits


def _analyze_html_and_headers(url: str, html: str, headers: Dict[str, Any]) -> Dict[str, List[Dict[str, str]]]:
    headers_text = " ".join([f"{k}: {v}" for k, v in headers.items()])
    text_blob = f"{html}\n{headers_text}"

    result = {}
    for category in TECH_RULES.keys():
        result[category] = _search_patterns(text_blob, category)

    return result


def _merge_category_hits(*results: Dict[str, List[Dict[str, str]]]) -> Dict[str, List[Dict[str, str]]]:
    merged: Dict[str, List[Dict[str, str]]] = {key: [] for key in TECH_RULES.keys()}
    seen = set()

    for result in results:
        for category, items in result.items():
            for item in items:
                key = (category, item["value"], item["evidence"])
                if key not in seen:
                    seen.add(key)
                    merged[category].append(item)

    return merged


def fingerprint_website_stack(company_url: str) -> Dict[str, Any]:
    """
    Fingerprint public website technologies from HTML, headers, script markers,
    and likely docs/developer pages.

    This does not claim backend certainty. It surfaces public web-stack and platform
    signals with evidence.

    Args:
        company_url: Company website URL, e.g. 'stripe.com' or 'https://bunq.com'

    Returns:
        A dictionary with categorized technology signals and metadata.
    """
    normalized_url = _normalize_url(company_url)

    try:
        home_response = _fetch(normalized_url)
    except Exception as e:
        return {
            "normalized_url": normalized_url,
            "domain": urlparse(normalized_url).netloc,
            "success": False,
            "error": str(e),
            "frontend_web": [],
            "cdn_edge": [],
            "analytics_marketing": [],
            "support_crm": [],
            "payments_fintech": [],
            "observability_security": [],
            "api_docs": [],
            "analyzed_urls": [],
            "summary": "",
        }

    home_html = home_response.text
    home_headers = dict(home_response.headers)
    home_analysis = _analyze_html_and_headers(normalized_url, home_html, home_headers)

    candidate_urls = _find_candidate_docs_links(normalized_url, home_html)
    analyzed_urls = [normalized_url]
    sub_analyses = []

    for url in candidate_urls:
        try:
            r = _fetch(url)
            analyzed_urls.append(url)
            sub_analyses.append(_analyze_html_and_headers(url, r.text, dict(r.headers)))
        except Exception:
            continue

    merged = _merge_category_hits(home_analysis, *sub_analyses)

    summary_parts = []
    if merged["frontend_web"]:
        summary_parts.append(
            "Frontend signals: " + ", ".join(item["value"] for item in merged["frontend_web"])
        )
    if merged["cdn_edge"]:
        summary_parts.append(
            "Delivery/edge signals: " + ", ".join(item["value"] for item in merged["cdn_edge"])
        )
    if merged["api_docs"]:
        summary_parts.append(
            "API/docs signals: " + ", ".join(item["value"] for item in merged["api_docs"])
        )
    if merged["observability_security"]:
        summary_parts.append(
            "Security/observability signals: "
            + ", ".join(item["value"] for item in merged["observability_security"])
        )

    return {
        "normalized_url": normalized_url,
        "domain": urlparse(normalized_url).netloc,
        "success": True,
        "error": None,
        "frontend_web": merged["frontend_web"],
        "cdn_edge": merged["cdn_edge"],
        "analytics_marketing": merged["analytics_marketing"],
        "support_crm": merged["support_crm"],
        "payments_fintech": merged["payments_fintech"],
        "observability_security": merged["observability_security"],
        "api_docs": merged["api_docs"],
        "analyzed_urls": analyzed_urls,
        "summary": " | ".join(summary_parts),
    }