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

HIRING_STACK_SCHEMA = {
    "type": "object",
    "properties": {
        "roles_detected": {
            "type": "array",
            "items": {"type": "string"},
        },
        "backend": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "role_hint": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "role_hint", "source", "evidence"],
            },
        },
        "frontend": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "role_hint": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "role_hint", "source", "evidence"],
            },
        },
        "mobile": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "role_hint": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "role_hint", "source", "evidence"],
            },
        },
        "cloud_infra": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "role_hint": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "role_hint", "source", "evidence"],
            },
        },
        "devops_observability": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "role_hint": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "role_hint", "source", "evidence"],
            },
        },
        "data_ai": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "role_hint": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "role_hint", "source", "evidence"],
            },
        },
        "security_compliance": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "string"},
                    "role_hint": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["value", "confidence", "role_hint", "source", "evidence"],
            },
        },
        "engineering_signals": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "signal": {"type": "string"},
                    "confidence": {"type": "string"},
                    "role_hint": {"type": "string"},
                    "source": {"type": "string"},
                    "evidence": {"type": "string"},
                },
                "required": ["signal", "confidence", "role_hint", "source", "evidence"],
            },
        },
        "summary": {"type": "string"},
        "gaps": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": [
        "roles_detected",
        "backend",
        "frontend",
        "mobile",
        "cloud_infra",
        "devops_observability",
        "data_ai",
        "security_compliance",
        "engineering_signals",
        "summary",
        "gaps",
    ],
}


def _empty_hiring_stack() -> dict:
    return {
        "roles_detected": [],
        "backend": [],
        "frontend": [],
        "mobile": [],
        "cloud_infra": [],
        "devops_observability": [],
        "data_ai": [],
        "security_compliance": [],
        "engineering_signals": [],
        "summary": "",
        "gaps": ["No reliable hiring or engineering stack signals found."],
    }


def _collect_hiring_text(scraped_data: dict) -> str:
    """
    Build a hiring-focused text bundle from scraped output.
    Prefers careers/jobs/engineering pages if available.
    """
    chunks = []

    categorized_pages = scraped_data.get("categorized_pages", {})
    preferred_categories = [
        "careers",
        "jobs",
        "engineering",
        "technology",
        "tech",
        "developers",
        "docs",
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
            if not page.get("success") or not page.get("text"):
                continue

            page_url = (page.get("url") or "").lower()
            page_title = (page.get("title") or "").lower()

            if any(
                hint in page_url or hint in page_title
                for hint in ["career", "job", "engineering", "developer", "tech", "technology"]
            ):
                label = page.get("title") or page.get("url", "")
                chunks.append(f"[HIRING PAGE | {label}]\n{page['text']}")

    if not chunks and scraped_data.get("homepage", {}).get("text"):
        homepage = scraped_data["homepage"]
        chunks.append(f"[HOMEPAGE | {homepage.get('url', '')}]\n{homepage['text']}")

    return "\n\n".join(chunks)[:20000]


def extract_hiring_stack(scraped_data: dict) -> dict:
    """
    Extract engineering stack clues from careers/jobs/engineering pages.
    Returns structured hiring-based stack signals with confidence and evidence.
    """
    domain = scraped_data.get("domain", "")
    website = scraped_data.get("normalized_url", "")
    hiring_text = _collect_hiring_text(scraped_data)

    prompt = f"""
You are a technical recruiting intelligence analyst.

Your task is to extract likely engineering stack signals from careers, jobs, and engineering-related website text.

Company domain: {domain}
Website: {website}

Instructions:
- Use only the provided text.
- Prioritize explicit mentions of languages, frameworks, cloud tools, infra, security, data platforms, CI/CD, and observability.
- If the text only weakly implies a stack, mark confidence as "low".
- If a tool or language is directly named in a hiring context, confidence can be "high".
- Confidence must be one of: high, medium, low.
- `role_hint` should be the likely role associated with the signal, such as "Backend Engineer", "Data Engineer", "Mobile Engineer", "Platform Engineer", or "".
- `source` should be a short label like "careers page", "job listing", "engineering page", or "homepage".
- `evidence` should be a short concrete snippet or paraphrase.
- Do not invent stack items.
- If there is no evidence for a category, return an empty list.
- `roles_detected` should list the roles or job families visible in the text.
- `gaps` should list major unknowns, like "No cloud vendor mentioned" or "No backend language explicitly stated".
- `summary` should be 2-4 sentences max.

Text:
{hiring_text}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=HIRING_STACK_SCHEMA,
        ),
    )

    if response.parsed is not None:
        return response.parsed

    if getattr(response, "text", None):
        try:
            return json.loads(response.text)
        except Exception:
            pass

    print("WARNING: extract_hiring_stack returned no parsed JSON. Falling back to empty hiring stack.")
    return _empty_hiring_stack()