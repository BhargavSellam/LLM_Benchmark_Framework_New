from __future__ import annotations

import math
import json
import os
import re

from benchmark.prompts.judge_prompt import RUBRIC, build_judge_prompt


def _extract_json(text: str) -> dict:
    text = (text or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start:end + 1])
        raise


def _call_judge(prompt: str, provider=None) -> tuple[str, str]:
    provider = (provider or os.getenv("JUDGE_PROVIDER", "openai")).lower()

    if provider == "openai":
        from openai import OpenAI
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        model = os.getenv("OPENAI_JUDGE_MODEL", os.getenv("OPENAI_MODEL", "gpt-5.6-sol"))
        r = client.responses.create(model=model, input=prompt)
        return r.output_text or "", f"OpenAI / {model}"

    if provider == "anthropic":
        from anthropic import Anthropic
        client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        model = os.getenv("ANTHROPIC_JUDGE_MODEL", os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6"))
        r = client.messages.create(
            model=model,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}],
        )
        text = "\n".join(getattr(b, "text", "") for b in r.content if getattr(b, "text", None))
        return text, f"Anthropic / {model}"

    if provider == "gemini":
        from google import genai
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        model = os.getenv("GEMINI_JUDGE_MODEL", os.getenv("GEMINI_MODEL", "gemini-3.7-flash"))
        r = client.models.generate_content(model=model, contents=prompt)
        return (getattr(r, "text", "") or ""), f"Google Gemini / {model}"

    raise ValueError("JUDGE_PROVIDER must be openai, anthropic, or gemini")


def _validate_scores(payload: dict, labels: list[str]) -> dict:
    responses = payload.get("responses", {})
    cleaned = {}
    for label in labels:
        item = responses.get(label, {})
        row = {}
        for criterion in RUBRIC:
            try:
                score = float(item.get(criterion))
            except (TypeError, ValueError):
                raise ValueError(f"Missing or invalid {criterion} for {label}")
            if not math.isfinite(score) or not 0 <= score <= 5:
                raise ValueError(f"Out of range {criterion} for {label}")
            row[criterion] = score
        row["reason"] = str(item.get("reason", ""))[:1000]
        for key in ('strengths','weaknesses','missing_requirements'):
            val = item.get(key, [])
            row[key] = [v[:500] for v in val[:8] if isinstance(v,str)] if isinstance(val,list) else []
        reasons = item.get('criterion_reasons', {})
        row['criterion_reasons'] = {k: reasons[k][:600] for k in RUBRIC if isinstance(reasons,dict) and isinstance(reasons.get(k),str)}
        row['improvements'] = str(item.get('improvements',''))[:1000]
        row["quality_percentage"] = round(
            sum(row[c] for c in RUBRIC) / (len(RUBRIC) * 5) * 100, 1
        )
        cleaned[label] = row
    return cleaned


def evaluate_anonymous(user_prompt: str, anonymous_responses: dict, provider=None) -> dict:
    judge_prompt = build_judge_prompt(user_prompt, anonymous_responses)
    try:
        if (provider or os.getenv("JUDGE_PROVIDER", "openai")).lower() == "local":
            from .local_judge import call_local
            # Score one candidate at a time to limit context and position effects.
            combined = {}
            raw_parts = []
            for label, text in anonymous_responses.items():
                if len(user_prompt) + len(text) > 12000:
                    raise ValueError("Local evaluator input exceeds 12,000 characters; shorten it.")
                raw_one, judge_identity = call_local(build_judge_prompt(user_prompt, {label: text}), [label])
                combined.update(_validate_scores(_extract_json(raw_one), [label]))
                raw_parts.append(raw_one)
            raw = json.dumps({"responses": combined})
        else:
            raw, judge_identity = _call_judge(judge_prompt, provider)
        payload = _extract_json(raw)
        scores = _validate_scores(payload, list(anonymous_responses.keys()))
        return {
            "ok": True,
            "method": "blinded_llm_as_a_judge",
            "judge": judge_identity,
            "scores": scores,
            "raw": raw, "prompt": judge_prompt,
            "notes": "",
            #"notes": "Reference-free rubric evaluation. Factual claims are not independently retrieved/verified in this MVP.",
            
    
        }
    except Exception as exc:
        return {
            "ok": False,
            "method": "blinded_llm_as_a_judge",
            "judge": provider or os.getenv("JUDGE_PROVIDER", "openai"),
            "prompt": judge_prompt,
            "scores": {},
            "error": f"{type(exc).__name__}: {exc}",
            "notes": "Judge call failed. Provider responses remain visible for troubleshooting.",
        }
