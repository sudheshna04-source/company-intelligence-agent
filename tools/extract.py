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

COMPANY_PROFILE_SCHEMA = {
    "type": "object",
    "properties": {
        "quick_facts": {
            "type": "object",
            "properties": {
                "company": {"type": "string"},
                "website": {"type": "string"},
                "linkedin": {"type": "string"},
                "hq": {"type": "string"},
                "founded": {"type": "string"},
                "employees": {"type": "string"},
            },
            "required": ["company", "website", "linkedin", "hq", "founded", "employees"],
        },
        "business_overview": {
            "type": "object",
            "properties": {
                "description": {"type": "string"},
                "main_products": {"type": "array", "items": {"type": "string"}},
                "customers": {"type": "string"},
                "target_industries": {"type": "array", "items": {"type": "string"}},
                "customer_size": {"type": "string"},
            },
            "required": [
                "description",
                "main_products",
                "customers",
                "target_industries",
                "customer_size",
            ],
        },
        "recent_developments": {
            "type": "object",
            "properties": {
                "funding": {"type": "string"},
                "expansion": {"type": "string"},
                "product_launches": {"type": "string"},
                "partnerships": {"type": "string"},
            },
            "required": ["funding", "expansion", "product_launches", "partnerships"],
        },
        "tech_platform_focus": {
            "type": "object",
            "properties": {
                "business_model": {"type": "string"},
                "cloud_stack": {"type": "string"},
                "integrations": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["business_model", "cloud_stack", "integrations"],
        },
        "market_position": {
            "type": "object",
            "properties": {
                "strengths": {"type": "array", "items": {"type": "string"}},
                "weaknesses": {"type": "array", "items": {"type": "string"}},
                "competitors": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["strengths", "weaknesses", "competitors"],
        },
    },
    "required": [
        "quick_facts",
        "business_overview",
        "recent_developments",
        "tech_platform_focus",
        "market_position",
    ],
}


def _empty_company_profile() -> dict:
    return {
        "quick_facts": {
            "company": "",
            "website": "",
            "linkedin": "",
            "hq": "",
            "founded": "",
            "employees": "",
        },
        "business_overview": {
            "description": "",
            "main_products": [],
            "customers": "",
            "target_industries": [],
            "customer_size": "",
        },
        "recent_developments": {
            "funding": "",
            "expansion": "",
            "product_launches": "",
            "partnerships": "",
        },
        "tech_platform_focus": {
            "business_model": "",
            "cloud_stack": "",
            "integrations": [],
        },
        "market_position": {
            "strengths": [],
            "weaknesses": [],
            "competitors": [],
        },
    }


def extract_company_profile(scraped_data: dict) -> dict:
    text = scraped_data.get("combined_text", "")
    domain = scraped_data.get("domain", "")
    url = scraped_data.get("normalized_url", "")

    prompt = f"""
You are a company research analyst.

Extract a structured company profile from the website content below.

Company domain: {domain}
Website: {url}

Rules:
- Use only information supported by the website text.
- If a field is unknown, return an empty string or empty list.
- Do not invent funding, employee count, competitors, or LinkedIn if missing.
- Return structured data only.

Website text:
{text[:25000]}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=COMPANY_PROFILE_SCHEMA,
        ),
    )

    if response.parsed is not None:
        return response.parsed

    if getattr(response, "text", None):
        try:
            return json.loads(response.text)
        except Exception:
            pass

    print("WARNING: extract_company_profile returned no parsed JSON. Falling back to empty profile.")
    return _empty_company_profile()