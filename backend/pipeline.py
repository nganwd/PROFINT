"""
PROFINT — Adaptive Pipeline Orchestrator
LLM-driven iterative pipeline:
1. Strategize → LLM plans search order
2. Collect → Execute next platform
3. Analyze → LLM verifies matches, extracts leads
4. Repeat → Until all platforms done or confidence threshold met
5. Synthesize → Final narrative, network graph, attribution
"""

import asyncio
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

from collectors.base_collector import TargetInput, CollectorResult
from collectors.google_collector import GoogleCollector
from collectors.github_collector import GitHubCollector
from collectors.linkedin_collector import LinkedInCollector
from collectors.facebook_collector import FacebookCollector
from collectors.username_enumerator import UsernameEnumerator
from collectors.image_scraper import ImageScraper
from analysis.strategist import create_search_plan, refine_search_plan
from analysis.correlator import correlate_results
from analysis.narrator import build_narrative


DATA_DIR = Path(__file__).parent / "data"

# Collector registry
COLLECTORS = {
    "google": GoogleCollector(),
    "github": GitHubCollector(),
    "linkedin": LinkedInCollector(),
    "facebook": FacebookCollector(),
    "username_enum": UsernameEnumerator(),
}


async def run_pipeline(
    target: TargetInput,
    gemini_api_key: str,
    on_progress: Optional[Callable] = None,
) -> dict:
    """
    Full adaptive pipeline.

    Args:
        target: TargetInput with seed data
        gemini_api_key: User's Gemini API key
        on_progress: Callback(stage, message, pct)

    Returns:
        Complete results dict with profile, network graph, and raw data
    """
    import os
    os.environ["GEMINI_API_KEY"] = gemini_api_key

    job_id = str(uuid.uuid4())[:8]

    def progress(stage: str, msg: str, pct: int = 0):
        if on_progress:
            on_progress(stage, msg, pct)
        print(f"  [{stage}] {msg}", flush=True)

    # ━━ Stage 1: LLM Strategy ━━━━━━━━━━━━━━━━━━━━━━━━━━━
    progress("strategy", "Analyzing seed data with Gemini...", 5)

    try:
        search_plan = await create_search_plan(target)
        strategy_text = search_plan.get("strategy", "Default strategy")
        progress("strategy", f"Strategy: {strategy_text}", 10)
    except Exception as e:
        progress("strategy", f"LLM strategy failed ({e}), using defaults", 10)
        search_plan = {
            "strategy": "Default plan",
            "search_order": [
                {"platform": "google", "queries": [target.full_name]},
                {"platform": "github", "queries": [target.full_name]},
                {"platform": "linkedin", "queries": [target.full_name]},
                {"platform": "username_enum", "queries": list(target.usernames)},
                {"platform": "facebook", "queries": [target.full_name]},
            ],
            "disambiguation_keys": [],
            "generated_usernames": [],
        }

    # Add generated usernames to target
    generated = search_plan.get("generated_usernames", [])
    for u in generated:
        if u and u not in target.usernames:
            target.usernames.append(u)

    # ━━ Stage 2+3: Iterative Collect → Analyze ━━━━━━━━━━
    all_results: list[dict] = []
    completed_platforms: list[str] = []
    search_order = search_plan.get("search_order", [])
    total_platforms = len(search_order)

    for round_idx, platform_entry in enumerate(search_order):
        platform_name = platform_entry.get("platform", "")
        queries = platform_entry.get("queries", [])
        reason = platform_entry.get("reason", "")

        if platform_name not in COLLECTORS:
            progress("collect", f"Unknown platform: {platform_name}, skipping", 0)
            continue

        # Calculate progress
        base_pct = 10 + int(60 * round_idx / max(total_platforms, 1))
        progress("collect", f"Round {round_idx+1}/{total_platforms}: {platform_name} — {reason}", base_pct)

        collector = COLLECTORS[platform_name]

        def make_collector_progress(pname, bpct):
            def _progress(msg):
                progress("collect", f"[{pname}] {msg}", bpct)
            return _progress

        try:
            results = await collector.collect(
                target=target,
                queries=queries,
                on_progress=make_collector_progress(platform_name, base_pct),
            )

            # Convert to dicts
            result_dicts = []
            for r in results:
                d = r.to_dict() if isinstance(r, CollectorResult) else r
                result_dicts.append(d)

            all_results.extend(result_dicts)
            completed_platforms.append(platform_name)

            progress("collect", f"[{platform_name}] Found {len(result_dicts)} results (total: {len(all_results)})", base_pct + 5)

        except Exception as e:
            progress("collect", f"[{platform_name}] Error: {e}", base_pct)
            completed_platforms.append(platform_name)

        # After each round, optionally refine strategy (skip for last platform)
        if round_idx < total_platforms - 1 and len(all_results) > 0:
            try:
                progress("analyze", "LLM refining search strategy...", base_pct + 8)
                refined = await refine_search_plan(
                    target=target,
                    current_plan=search_plan,
                    collected_results=all_results,
                    completed_platforms=completed_platforms,
                )
                # Update remaining search order with refined queries
                new_order = refined.get("search_order", [])
                if new_order:
                    # Replace remaining entries
                    remaining = [e for e in new_order if e.get("platform") not in completed_platforms]
                    if remaining:
                        search_order[round_idx + 1:] = remaining[:total_platforms - round_idx - 1]

                progress("analyze", f"Strategy refined: {refined.get('analysis', '')[:100]}", base_pct + 10)
            except Exception as e:
                progress("analyze", f"Strategy refinement failed: {e}", base_pct + 10)

    # ━━ Stage 4: Download Images & Documents ━━━━━━━━━━━━━
    progress("download", "Downloading images and documents...", 75)

    image_scraper = ImageScraper()
    download_results = {}
    try:
        download_results = await image_scraper.download_from_results(
            job_id=job_id,
            collector_results=[CollectorResult(**r) if isinstance(r, dict) else r for r in all_results],
            on_progress=lambda msg: progress("download", msg, 78),
        )
    except Exception as e:
        progress("download", f"Download error: {e}", 78)

    # ━━ Stage 5: Identity Correlation ━━━━━━━━━━━━━━━━━━━
    progress("correlate", "Gemini correlating identities...", 80)

    disambiguation_keys = search_plan.get("disambiguation_keys", [])
    try:
        correlation = await correlate_results(
            target_summary=target.summary(),
            results=all_results,
            disambiguation_keys=disambiguation_keys,
        )
    except Exception as e:
        progress("correlate", f"Correlation error: {e}, using all results", 83)
        correlation = {
            "confirmed_profiles": [{"index": i, "confidence": 0.5} for i in range(len(all_results))],
            "rejected_profiles": [],
            "uncertain_profiles": [],
            "extracted_info": {"emails": [], "phones": [], "locations": [], "workplaces": [], "schools": [], "skills": [], "websites": []},
            "network_graph": {"nodes": [], "edges": []},
        }

    progress("correlate", "Identity correlation complete", 85)

    # Build confirmed results list
    confirmed_indices = {p["index"] for p in correlation.get("confirmed_profiles", [])}
    confirmed_results = [all_results[i] for i in confirmed_indices if i < len(all_results)]
    if not confirmed_results:
        confirmed_results = all_results  # Use all if none confirmed

    # ━━ Stage 6: Narrative Synthesis ━━━━━━━━━━━━━━━━━━━━
    progress("narrative", "Gemini building profile narrative...", 88)

    try:
        profile = await build_narrative(
            target_summary=target.summary(),
            confirmed_results=confirmed_results,
            extracted_info=correlation.get("extracted_info", {}),
            network_graph=correlation.get("network_graph", {}),
        )
    except Exception as e:
        progress("narrative", f"Narrative error: {e}", 90)
        profile = {
            "narrative": "Unable to generate narrative.",
            "confidence_score": 0.0,
            "platform_attribution": {},
        }

    progress("narrative", "Profile narrative complete", 93)

    # ━━ Save Results ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    progress("save", "Saving results...", 95)

    results_bundle = {
        "job_id": job_id,
        "metadata": {
            "target_input": target.to_dict(),
            "collected_at": datetime.now(tz=timezone.utc).isoformat(),
            "total_results": len(all_results),
            "confirmed_results": len(confirmed_results),
            "platforms_searched": completed_platforms,
            "search_strategy": search_plan.get("strategy", ""),
        },
        "profile": profile,
        "correlation": correlation,
        "network_graph": correlation.get("network_graph", {"nodes": [], "edges": []}),
        "all_results": all_results,
        "confirmed_results": confirmed_results,
        "downloads": download_results,
    }

    # Save to disk
    job_dir = DATA_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    output_path = job_dir / "results.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results_bundle, f, indent=2, ensure_ascii=False, default=str)

    progress("done", f"Complete! Saved to {output_path}", 100)
    return results_bundle
