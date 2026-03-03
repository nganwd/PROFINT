"""
PROFINT — Narrative Builder
Gemini-powered module that synthesizes all confirmed data into a structured
profile and a human-readable narrative covering personal and professional life.
"""

import json

from analysis.llm_client import generate_json


async def build_narrative(
    target_summary: str,
    confirmed_results: list[dict],
    extracted_info: dict,
    network_graph: dict,
) -> dict:
    """
    Build a comprehensive profile narrative from all confirmed data.

    Returns:
        {
            "personal": { ... },
            "professional": { ... },
            "contact": { ... },
            "digital_footprint": { ... },
            "platform_attribution": { ... },
            "narrative": "Full text narrative...",
            "confidence_score": 0.87
        }
    """
    # Prepare data for LLM
    profiles_summary = []
    for r in confirmed_results[:30]:
        profiles_summary.append({
            "platform": r.get("platform", ""),
            "display_name": r.get("display_name", ""),
            "username": r.get("username", ""),
            "bio": r.get("bio", "")[:400],
            "location": r.get("location", ""),
            "email": r.get("email", ""),
            "skills": r.get("skills", []),
            "work_history": r.get("work_history", []),
            "education": r.get("education", []),
            "confidence": r.get("confidence", 0),
            "data": {k: v for k, v in r.get("data", {}).items()
                     if k not in ("repos",) and isinstance(v, (str, int, float, bool))},
        })

    prompt = f"""You are an OSINT intelligence report writer. Synthesize all confirmed data about a target into a comprehensive profile.

TARGET SEED DATA:
{target_summary}

CONFIRMED PROFILES:
{json.dumps(profiles_summary, indent=2)}

EXTRACTED INFORMATION:
{json.dumps(extracted_info, indent=2)}

NETWORK RELATIONSHIPS:
{json.dumps(network_graph, indent=2)}

YOUR TASK:
Create a comprehensive intelligence profile with:
1. **Personal section**: Name, age range (estimate if possible), location, interests, lifestyle indicators
2. **Professional section**: Current role, company, skills, experience level, career trajectory
3. **Contact section**: All discovered emails, phones, addresses, personal websites
4. **Digital footprint section**: Platforms found on, activity level, estimated time online
5. **Platform attribution**: What % of the profile data came from each platform (must sum to 100)
6. **Narrative**: A 3-5 paragraph narrative telling the person's story from personal to professional life, including their skills and interests. Write analytically but respectfully. Do NOT make up information — only use what was found.
7. **Confidence score**: Overall confidence (0.0–1.0) in the accuracy of this profile

Respond in JSON:
{{
    "personal": {{
        "full_name": "",
        "age_range": "",
        "location": "",
        "nationality": "",
        "interests": [],
        "lifestyle_indicators": []
    }},
    "professional": {{
        "current_role": "",
        "company": "",
        "industry": "",
        "skills": [],
        "experience_years": "",
        "career_trajectory": "",
        "education": []
    }},
    "contact": {{
        "emails": [],
        "phones": [],
        "addresses": [],
        "websites": [],
        "social_profiles": []
    }},
    "digital_footprint": {{
        "platforms": [],
        "total_accounts_found": 0,
        "activity_level": "low/medium/high",
        "online_since": ""
    }},
    "platform_attribution": {{
        "linkedin": 0,
        "github": 0,
        "google": 0,
        "facebook": 0,
        "username_enum": 0
    }},
    "narrative": "Multi-paragraph narrative...",
    "confidence_score": 0.0
}}"""

    try:
        return await generate_json(prompt, temperature=0.4)
    except Exception:
        return _fallback_profile(target_summary, confirmed_results)


def _fallback_profile(target_summary: str, results: list[dict]) -> dict:
    """Fallback profile if LLM fails."""
    # Aggregate basic info from results
    emails = set()
    skills = set()
    platforms = set()

    for r in results:
        if r.get("email"):
            emails.add(r["email"])
        skills.update(r.get("skills", []))
        platforms.add(r.get("platform", ""))

    return {
        "personal": {"full_name": "", "age_range": "", "location": "", "nationality": "", "interests": [], "lifestyle_indicators": []},
        "professional": {"current_role": "", "company": "", "industry": "", "skills": sorted(skills), "experience_years": "", "career_trajectory": "", "education": []},
        "contact": {"emails": sorted(emails), "phones": [], "addresses": [], "websites": [], "social_profiles": []},
        "digital_footprint": {"platforms": sorted(platforms), "total_accounts_found": len(results), "activity_level": "unknown", "online_since": ""},
        "platform_attribution": {},
        "narrative": "Unable to generate narrative — LLM was unavailable. Raw data is available in the results.",
        "confidence_score": 0.3,
    }
