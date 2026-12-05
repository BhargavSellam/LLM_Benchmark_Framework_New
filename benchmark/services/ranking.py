QUALITY_CRITERIA = [
    "correctness", "relevance", "completeness", "coherence", "clarity", "instruction_following"
]


def rank_results(provider_results: list[dict], judge_scores: dict, label_map: dict) -> list[dict]:
    ranked = []
    for label, provider_index in label_map.items():
        provider = dict(provider_results[provider_index])
        score = judge_scores.get(label, {})
        provider["anonymous_label"] = label
        provider["scores"] = score
        provider["quality_percentage"] = score.get("quality_percentage")
        ranked.append(provider)

    available = [x for x in ranked if x.get("quality_percentage") is not None and not x.get("error")]
    unavailable = [x for x in ranked if x not in available]
    available.sort(key=lambda x: x["quality_percentage"], reverse=True)
    return available + unavailable
