import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types

env_path = Path(__file__).resolve().parent.parent / "company_research_agent" / ".env"
load_dotenv(env_path)

MODEL = os.getenv("MODEL", "gemini-2.5-flash")
API_KEY = os.getenv("GOOGLE_API_KEY")

client = genai.Client(api_key=API_KEY)

TECH_PROFILE_SCHEMA = {
    "type": "object",
    "properties": {
        "cloud_stack": {
            "type": "object",
            "properties": {
                "value": {"type": "string"},
                "confidence": {"type": "string"},
                "evidence": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["value", "confidence", "evidence"],
        },
        "languages_frameworks": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "source", "evidence"],
            },
        },
        "infra_devops": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "source", "evidence"],
            },
        },
        "data_ai": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "source", "evidence"],
            },
        },
        "security_compliance": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "source", "evidence"],
            },
        },
        "api_standards": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "source", "evidence"],
            },
        },
        "key_integrations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "source", "evidence"],
            },
        },
        "engineering_hiring_signals": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "role_hint": {"type": "string"},
                    "tech_signal": {"type": "string"},
                    "confidence": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["role_hint", "tech_signal", "confidence", "source", "evidence"],
            },
        },
        "summary": {"type": "string"},
    },
    "required": [
        "cloud_stack",
        "languages_frameworks",
        "infra_devops",
        "data_ai",
        "security_compliance",
        "api_standards",
        "key_integrations",
        "engineering_hiring_signals",
        "summary",
    ],
}


def _empty_tech_profile() -> dict:
    return {
        "cloud_stack": {
            "value": "",
            "confidence": "low",
            "evidence": [],
        },
        "languages_frameworks": [],
        "infra_devops": [],
        "data_ai": [],
        "security_compliance": [],
        "api_standards": [],
        "key_integrations": [],
        "engineering_hiring_signals": [],
        "summary": "",
    }


def _collect_tech_text(scraped_data: dict) -> str:
    """
    Build a tech-focused text bundle from scraped output.
    Works with both:
    - old scraper output: homepage + discovered_pages
    - richer output: categorized_pages dict
    """
    chunks = []

    homepage = scraped_data.get("homepage")
    if homepage and homepage.get("success") and homepage.get("text"):
        chunks.append(f"[HOMEPAGE | {homepage.get('url', '')}]\n{homepage['text']}")

    categorized_pages = scraped_data.get("categorized_pages", {})
    preferred_categories = [
        "careers",
        "jobs",
        "engineering",
        "developers",
        "docs",
        "documentation",
        "api",
        "integrations",
        "security",
        "blog",
        "news",
        "product",
        "platform",
        "about",
    ]

    if categorized_pages:
        for category in preferred_categories:
            pages = categorized_pages.get(category, [])
            for page in pages:
                if page.get("success") and page.get("text"):
                    label = page.get("title") or page.get("url") or category
                    chunks.append(f"[{category.upper()} | {label}]\n{page['text']}")
    else:
        for page in scraped_data.get("discovered_pages", []):
            if page.get("success") and page.get("text"):
                label = page.get("title") or page.get("url", "")
                chunks.append(f"[DISCOVERED PAGE | {label}]\n{page['text']}")

    return "\n\n".join(chunks)[:25000]


def extract_tech_profile(scraped_data: dict) -> dict:
    """
    Extract tech/platform signals from scraped company content, especially
    careers, docs, engineering, API, integration, security, and blog pages.

    Returns structured tech findings with confidence and evidence.
    """
    domain = scraped_data.get("domain", "")
    website = scraped_data.get("normalized_url", "")
    tech_text = _collect_tech_text(scraped_data)

    prompt = f"""
You are a technical company intelligence analyst.

Your task is to infer and extract the company's likely technology stack and platform signals
from website content, especially careers, engineering, docs, API, security, integrations,
and blog/news pages.

Company domain: {domain}
Website: {website}

Instructions:
- Use only information supported by the provided text.
- Prefer explicit mentions over inference.
- If something is inferred from hiring/careers language, mark confidence as "medium" unless the evidence is very direct.
- If no evidence exists, return empty values/lists.
- Confidence must be one of: high, medium, low.
- Evidence should be short and concrete, ideally quoting or paraphrasing the supporting snippet.
- Do not invent AWS/Azure/GCP, Kubernetes, languages, frameworks, or tools.
- If open API, integrations, compliance, or mobile-first architecture are mentioned, capture them.
- `cloud_stack.value` should be a short string like "AWS", "Azure", "GCP", "Multi-cloud", or "" if unknown.
- `summary` should be 2-4 sentences max, focused on the most important technical signals.

Website text:
{tech_text}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=TECH_PROFILE_SCHEMA,
        ),
    )

    if response.parsed is not None:
        return response.parsed

    if getattr(response, "text", None):
        try:
            return json.loads(response.text)
        except Exception:
            pass

    print("WARNING: extract_tech_profile returned no parsed JSON. Falling back to empty tech profile.")
    return _empty_tech_profile()