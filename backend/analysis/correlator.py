"""
PROFINT — Identity Correlator
Gemini-powered engine that cross-references collector results to determine
which profiles belong to the same person, assigns confidence scores,
and generates network graph data.
"""

import json

from analysis.llm_client import generate_json


async def correlate_results(
    target_summary: str,
    results: list[dict],
    disambiguation_keys: list[str],
) -> dict:
    """
    Cross-reference all collector results to determine which belong to the target.

    Args:
        target_summary: Human-readable summary of target info
        results: All CollectorResult dicts from all platforms
        disambiguation_keys: Facts to help distinguish the target

    Returns:
        {
            "confirmed_profiles": [...],  # Results confirmed as the target
            "rejected_profiles": [...],   # Results NOT the target
            "uncertain_profiles": [...],  # Needs manual review
            "network_graph": {
                "nodes": [...],
                "edges": [...]
            },
            "extracted_info": {
                "emails": [],
                "phones": [],
                "locations": [],
                "workplaces": [],
                "skills": []
            }
        }
    """
    # Prepare results summary for the LLM
    profiles_for_llm = []
    for i, r in enumerate(results[:40]):  # Cap for context
        profiles_for_llm.append({
            "index": i,
            "platform": r.get("platform", ""),
            "profile_url": r.get("profile_url", ""),
            "display_name": r.get("display_name", ""),
            "username": r.get("username", ""),
            "bio": r.get("bio", "")[:300],
            "location": r.get("location", ""),
            "email": r.get("email", ""),
            "skills": r.get("skills", [])[:10],
            "work_history": r.get("work_history", [])[:3],
            "education": r.get("education", [])[:3],
            "data": {k: v for k, v in r.get("data", {}).items()
                     if k in ("company", "headline", "detected_platform", "platform_display")},
        })

    prompt = f"""You are an OSINT identity correlation analyst. Your task is to determine which of the following profiles belong to the SAME target person.

TARGET INFORMATION:
{target_summary}

DISAMBIGUATION KEYS (facts that identify the target):
{json.dumps(disambiguation_keys)}

COLLECTED PROFILES:
{json.dumps(profiles_for_llm, indent=2)}

YOUR TASK:
1. For each profile, determine if it belongs to the target person
2. Assign a confidence score (0.0–1.0) to each
3. Extract ALL contact information found across confirmed profiles
4. Build a network graph showing relationships between the target, platforms, organizations, and related people
5. Mark uncertain profiles that might need manual verification

CONFIDENCE GUIDELINES:
- 0.9–1.0: Strong match (name + workplace + location all match)
- 0.7–0.9: Likely match (name + one other factor matches)
- 0.4–0.7: Possible match (only name matches or partial info)
- 0.0–0.4: Unlikely match

NETWORK GRAPH NODE TYPES:
- "target": The target person (always exactly 1)
- "platform": A confirmed platform account
- "organization": An employer, school, or organization
- "person": A related person (colleague, friend, connection)
- "skill": A skill or interest area

NETWORK GRAPH EDGE TYPES:
- "has_account": target → platform
- "works_at": target → organization
- "studied_at": target → organization
- "knows": target → person
- "colleague_of": target → person
- "has_skill": target → skill

Respond in JSON:
{{
    "confirmed_profiles": [
        {{"index": 0, "confidence": 0.95, "reason": "..."}}
    ],
    "rejected_profiles": [
        {{"index": 1, "confidence": 0.1, "reason": "..."}}
    ],
    "uncertain_profiles": [
        {{"index": 2, "confidence": 0.5, "reason": "..."}}
    ],
    "extracted_info": {{
        "emails": [],
        "phones": [],
        "locations": [],
        "workplaces": [],
        "schools": [],
        "skills": [],
        "websites": []
    }},
    "network_graph": {{
        "nodes": [
            {{"id": "target", "type": "target", "label": "John Smith"}},
            {{"id": "linkedin_1", "type": "platform", "label": "LinkedIn", "url": "..."}},
            {{"id": "org_1", "type": "organization", "label": "Acme Corp"}}
        ],
        "edges": [
            {{"source": "target", "target": "linkedin_1", "type": "has_account", "label": "LinkedIn"}},
            {{"source": "target", "target": "org_1", "type": "works_at", "label": "works at"}}
        ]
    }}
}}"""

    try:
        correlation = await generate_json(prompt, temperature=0.2)
    except Exception:
        correlation = _fallback_correlation(results)

    # Apply confidence scores back to results
    confirmed_indices = set()
    for item in correlation.get("confirmed_profiles", []):
        idx = item.get("index", -1)
        if 0 <= idx < len(results):
            results[idx]["confidence"] = item.get("confidence", 0.5)
            confirmed_indices.add(idx)

    for item in correlation.get("uncertain_profiles", []):
        idx = item.get("index", -1)
        if 0 <= idx < len(results):
            results[idx]["confidence"] = item.get("confidence", 0.3)

    for item in correlation.get("rejected_profiles", []):
        idx = item.get("index", -1)
        if 0 <= idx < len(results):
            results[idx]["confidence"] = item.get("confidence", 0.1)

    return correlation


def _fallback_correlation(results: list[dict]) -> dict:
    """Fallback if LLM fails."""
    return {
        "confirmed_profiles": [{"index": i, "confidence": 0.5, "reason": "LLM unavailable"} for i in range(len(results))],
        "rejected_profiles": [],
        "uncertain_profiles": [],
        "extracted_info": {"emails": [], "phones": [], "locations": [], "workplaces": [], "schools": [], "skills": [], "websites": []},
        "network_graph": {"nodes": [{"id": "target", "type": "target", "label": "Unknown"}], "edges": []},
    }
