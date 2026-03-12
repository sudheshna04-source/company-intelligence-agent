def normalize_for_ppt(company_intelligence: dict, sales_playbook: dict) -> dict:
    """
    Convert raw company intelligence + sales playbook into a compact,
    presentation-ready 4-slide structure.
    """

    quick_facts = company_intelligence.get("quick_facts", {})
    business = company_intelligence.get("business_overview", {})
    recent = company_intelligence.get("recent_developments", {})
    tech = company_intelligence.get("tech_platform_focus", {})
    market = company_intelligence.get("market_position", {})

    tech_signals = tech.get("tech_signals", {})
    fingerprint = tech_signals.get("website_fingerprint", {})
    hiring = tech_signals.get("hiring_signals", {})
    content_based = tech_signals.get("content_based", {})

    recommended_services = sales_playbook.get("recommended_service_lines", [])
    buyer_personas = sales_playbook.get("buyer_personas", [])
    next_steps = sales_playbook.get("next_steps", [])

    slide_1 = {
        "title": f"{quick_facts.get('company', 'Company')} Snapshot",
        "subtitle": "Business overview and quick facts",
        "bullets_left": [
            f"Website: {quick_facts.get('website', '')}",
            f"HQ: {quick_facts.get('hq', '')}",
            f"Founded: {quick_facts.get('founded', '')}",
            f"Employees: {quick_facts.get('employees', '')}",
        ],
        "bullets_right": [
            f"Overview: {business.get('description', '')}",
            f"Customers: {business.get('customers', '')}",
            f"Customer Size: {business.get('customer_size', '')}",
            f"Target Industries: {', '.join(business.get('target_industries', []))}",
        ],
    }

    tech_summary = tech.get("tech_summary", "")
    api_items = [x.get("value", "") for x in content_based.get("api_standards", []) if isinstance(x, dict)]
    fingerprint_items = [x.get("value", "") for x in fingerprint.get("frontend_web", []) if isinstance(x, dict)]
    integrations = tech.get("integrations", [])
    hiring_roles = hiring.get("roles_detected", [])

    slide_2 = {
        "title": "Tech, Platform & Growth Signals",
        "subtitle": "Technical posture and recent developments",
        "bullets_left": [
            f"Business Model: {tech.get('business_model', '')}",
            f"Cloud Stack: {tech.get('cloud_stack', '')}",
            f"API / Docs Signals: {', '.join(api_items[:4])}",
            f"Frontend / Public Stack Signals: {', '.join(fingerprint_items[:4])}",
            f"Hiring Signals: {', '.join(hiring_roles[:4])}",
        ],
        "bullets_right": [
            f"Expansion: {recent.get('expansion', '')}",
            f"Funding: {recent.get('funding', '')}",
            f"Product Launches: {recent.get('product_launches', '')}",
            f"Partnerships: {recent.get('partnerships', '')}",
            f"Key Integrations: {', '.join(integrations[:6])}",
            f"Tech Summary: {tech_summary}",
        ],
    }

    service_lines = [
        f"{item.get('service', '')} ({item.get('priority', '')}) - {item.get('why', '')}"
        for item in recommended_services[:4]
    ]

    value_prop = sales_playbook.get("digy4_value_proposition", {})
    value_prop_lines = (
        value_prop.get("testing_services", [])[:2]
        + value_prop.get("full_stack_development", [])[:2]
        + value_prop.get("product_support", [])[:2]
        + value_prop.get("staff_augmentation", [])[:2]
    )

    slide_3 = {
        "title": "Why Digy4",
        "subtitle": "Recommended service lines and commercial fit",
        "bullets_left": service_lines,
        "bullets_right": [
            sales_playbook.get("digy4_fit_summary", ""),
            sales_playbook.get("recommended_pitch_angle", ""),
            *sales_playbook.get("pain_points_to_target", [])[:4],
            *value_prop_lines[:4],
        ],
    }

    persona_lines = [
        f"{p.get('role', '')} - {p.get('message_angle', '')}"
        for p in buyer_personas[:4]
    ]

    engagement = sales_playbook.get("engagement_model", {})

    slide_4 = {
        "title": "Engagement Strategy",
        "subtitle": "Buyer personas, engagement model, and next steps",
        "bullets_left": [
            f"Recommended Model: {engagement.get('recommended_model', '')}",
            f"Why: {engagement.get('why', '')}",
            f"Cost Savings: {engagement.get('cost_savings_range', '')}",
            f"Ramp-Up: {engagement.get('ramp_up_message', '')}",
            f"Delivery Model: {engagement.get('delivery_model_message', '')}",
        ],
        "bullets_right": [
            *persona_lines,
            *sales_playbook.get("talk_track", [])[:3],
            *next_steps[:4],
        ],
    }

    return {
        "company_name": quick_facts.get("company", "Company"),
        "slides": [slide_1, slide_2, slide_3, slide_4],
    }