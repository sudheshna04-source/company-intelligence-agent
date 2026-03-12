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

SALES_PLAYBOOK_SCHEMA = {
    "type": "object",
    "properties": {
        "digy4_fit_summary": {"type": "string"},
        "recommended_service_lines": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "service": {"type": "string"},
                    "priority": {"type": "string"},
                    "why": {"type": "string"},
                    "evidence": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                },
                "required": ["service", "priority", "why", "evidence"],
            },
        },
        "engagement_model": {
            "type": "object",
            "properties": {
                "recommended_model": {"type": "string"},
                "why": {"type": "string"},
                "cost_savings_range": {"type": "string"},
                "ramp_up_message": {"type": "string"},
                "delivery_model_message": {"type": "string"},
            },
            "required": [
                "recommended_model",
                "why",
                "cost_savings_range",
                "ramp_up_message",
                "delivery_model_message",
            ],
        },
        "buyer_personas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "role": {"type": "string"},
                    "why_relevant": {"type": "string"},
                    "message_angle": {"type": "string"},
                },
                "required": ["role", "why_relevant", "message_angle"],
            },
        },
        "pain_points_to_target": {
            "type": "array",
            "items": {"type": "string"},
        },
        "digy4_value_proposition": {
            "type": "object",
            "properties": {
                "product_support": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "testing_services": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "full_stack_development": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "staff_augmentation": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": [
                "product_support",
                "testing_services",
                "full_stack_development",
                "staff_augmentation",
            ],
        },
        "recommended_pitch_angle": {"type": "string"},
        "talk_track": {
            "type": "array",
            "items": {"type": "string"},
        },
        "next_steps": {
            "type": "array",
            "items": {"type": "string"},
        },
        "risks_or_objections": {
            "type": "array",
            "items": {"type": "string"},
        },
    },
    "required": [
        "digy4_fit_summary",
        "recommended_service_lines",
        "engagement_model",
        "buyer_personas",
        "pain_points_to_target",
        "digy4_value_proposition",
        "recommended_pitch_angle",
        "talk_track",
        "next_steps",
        "risks_or_objections",
    ],
}


def build_sales_playbook_from_json(company_intelligence_json: str) -> str:
    """
    Build a Digy4 sales playbook from company intelligence JSON text.
    Returns a strict JSON string.
    """
    company_intelligence = json.loads(company_intelligence_json)

    prompt = f"""
You are a B2B technology sales strategy analyst building a sales playbook for Digy4.

About Digy4:
- product support
- testing services
- full stack development
- staff augmentation
- quick team ramp-up
- 20-50% cost savings
- accelerated release cycles through tools/automation
- onsite delivery oversight for right-shoring and cultural alignment

Use the company intelligence below and produce a commercially sharp sales playbook.

Guidance:
- Be practical and specific.
- Tie all recommendations to the company intelligence.
- Priority must be one of: high, medium, low.
- Do not invent unsupported company facts.
- Return only structured data.

Company intelligence:
{company_intelligence}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=SALES_PLAYBOOK_SCHEMA,
        ),
    )

    return json.dumps(response.parsed, ensure_ascii=False)