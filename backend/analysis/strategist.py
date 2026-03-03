"""
PROFINT — LLM Strategist
Gemini-powered search strategist that analyzes seed data, decides which
platforms to search first, generates targeted queries, and refines strategy
after each collection round.
"""

import json

from collectors.base_collector import TargetInput
from analysis.llm_client import generate_json


async def create_search_plan(target: TargetInput) -> dict:
    """
    Analyze seed data and create a prioritized search plan.

    Returns:
        {
            "strategy": "explanation of approach",
            "search_order": [
                {"platform": "linkedin", "reason": "...", "queries": ["..."]},
                {"platform": "github", "reason": "...", "queries": ["..."]},
                ...
            ],
            "disambiguation_keys": ["works at X", "based in Y"],
            "generated_usernames": ["jsmith", "john.smith"]
        }
    """
    prompt = f"""You are an OSINT (Open Source Intelligence) analyst. A user wants to find information about a person. 
Analyze the seed data below and create a search strategy.

TARGET INFORMATION:
{target.summary()}

YOUR TASK:
1. Analyze what information we have and what's missing
2. Decide which platforms to search FIRST based on the available data
3. Generate specific search queries for each platform
4. Identify disambiguation keys (facts that help distinguish this person from others with similar names)
5. Generate likely usernames this person might use

PLATFORM OPTIONS:
- "linkedin" — Best when we know workplace, job title, or professional info
- "github" — Best when target is likely technical (programmer, engineer, developer)
- "google" — Broad search, good for finding PDFs, news articles, mentions
- "facebook" — Best when we know location, friends, or personal interests
- "username_enum" — Check usernames across 50+ social platforms

RULES:
- Put the platform with the STRONGEST signal first
- If we have workplace info, LinkedIn should be high priority
- If we have email, Google search for that email is valuable
- If we have usernames, username enumeration should be prioritized
- Generate 2-4 specific queries per platform
- For Google queries, use search operators like site:, filetype:, quotes

Respond in JSON format:
{{
    "strategy": "Brief explanation of your approach",
    "search_order": [
        {{
            "platform": "platform_name",
            "priority": 1,
            "reason": "Why search this first",
            "queries": ["query1", "query2"]
        }}
    ],
    "disambiguation_keys": ["key fact 1", "key fact 2"],
    "generated_usernames": ["username1", "username2"]
}}"""

    try:
        return await generate_json(prompt, temperature=0.3)
    except Exception:
        return _default_plan(target)


async def refine_search_plan(
    target: TargetInput,
    current_plan: dict,
    collected_results: list[dict],
    completed_platforms: list[str],
) -> dict:
    """
    After each collection round, refine the search plan based on new data.

    Args:
        target: Original target input
        current_plan: Current search plan
        collected_results: Results collected so far (as dicts)
        completed_platforms: Platforms already searched

    Returns:
        Updated search plan with remaining platforms and new queries
    """
    # Summarize collected data
    results_summary = []
    for r in collected_results[:20]:  # Cap for context length
        results_summary.append({
            "platform": r.get("platform", ""),
            "display_name": r.get("display_name", ""),
            "username": r.get("username", ""),
            "bio": r.get("bio", "")[:200],
            "location": r.get("location", ""),
            "email": r.get("email", ""),
            "profile_url": r.get("profile_url", ""),
            "confidence": r.get("confidence", 0),
        })

    prompt = f"""You are an OSINT analyst refining a search strategy. Review what we've found so far and update the plan.

ORIGINAL TARGET:
{target.summary()}

PLATFORMS ALREADY SEARCHED: {', '.join(completed_platforms)}

DATA COLLECTED SO FAR:
{json.dumps(results_summary, indent=2)}

CURRENT PLAN:
{json.dumps(current_plan, indent=2)}

YOUR TASK:
1. Review collected data — did we find the right person?
2. Extract any NEW leads (new emails, usernames, employer names, etc.)
3. Update the search plan for REMAINING platforms only
4. Add new queries based on discovered information
5. Adjust priorities if needed

ONLY include platforms NOT yet searched.

Respond in JSON format:
{{
    "analysis": "What we found and whether it matches the target",
    "new_leads": ["lead1", "lead2"],
    "confidence_so_far": 0.0-1.0,
    "search_order": [
        {{
            "platform": "platform_name",
            "priority": 1,
            "reason": "Why search this next",
            "queries": ["query1", "query2"]
        }}
    ],
    "disambiguation_keys": ["updated key facts"]
}}"""

    try:
        return await generate_json(prompt, temperature=0.3)
    except Exception:
        return current_plan


def _default_plan(target: TargetInput) -> dict:
    """Fallback search plan if LLM fails."""
    order = []
    queries_base = []
    if target.full_name:
        queries_base.append(target.full_name)

    if target.workplace:
        order.append({
            "platform": "linkedin",
            "priority": 1,
            "reason": "Workplace known — LinkedIn most likely to match",
            "queries": [f"{target.full_name} {target.workplace}"] if target.full_name else [target.workplace],
        })

    order.append({
        "platform": "google",
        "priority": 2,
        "reason": "Broad search across the web",
        "queries": queries_base[:3] if queries_base else [""],
    })

    if target.usernames or target.emails:
        order.append({
            "platform": "github",
            "priority": 3,
            "reason": "Check technical profiles",
            "queries": list(target.usernames) + list(target.emails),
        })

    order.append({
        "platform": "username_enum",
        "priority": 4,
        "reason": "Enumerate usernames across platforms",
        "queries": list(target.usernames) if target.usernames else queries_base,
    })

    order.append({
        "platform": "facebook",
        "priority": 5,
        "reason": "Check Facebook presence",
        "queries": queries_base,
    })

    return {
        "strategy": "Default search plan",
        "search_order": order,
        "disambiguation_keys": [],
        "generated_usernames": [],
    }
