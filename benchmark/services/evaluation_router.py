"""Maps each supported research domain to its evaluation strategy.

The six rubric scores are common to every domain. Domain-specific verification is
represented separately so the UI/methodology does not imply that an LLM judge alone
provides objective ground truth.
"""
from __future__ import annotations

EVALUATION_STRATEGIES = {
    "coding": {
        "label": "Rubric judge + functional testing",
        "primary": "blinded_llm_as_a_judge",
        "verification": "functional_testing",
    },
    "reasoning": {
        "label": "Rubric judge + reasoning verification",
        "primary": "blinded_llm_as_a_judge",
        "verification": "reasoning_validation",
    },
    "factual": {
        "label": "Rubric judge + factual verification",
        "primary": "blinded_llm_as_a_judge",
        "verification": "factual_verification",
    },
    "writing": {
        "label": "Rubric judge",
        "primary": "blinded_llm_as_a_judge",
        "verification": "human_validation",
    },
    "data": {
        "label": "Rubric judge + numerical/data verification",
        "primary": "blinded_llm_as_a_judge",
        "verification": "data_validation",
    },
}


def get_evaluation_strategy(domain: str) -> dict:
    return EVALUATION_STRATEGIES.get(domain, {})
