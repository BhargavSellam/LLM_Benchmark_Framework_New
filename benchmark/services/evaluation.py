import re, math, unicodedata
from collections import Counter

def normalise_text(text):
    return " ".join("".join(" " if unicodedata.category(c).startswith("P") else c for c in str(text or "").casefold()).split())

def exact_match(response, reference):
    return float(normalise_text(response)==normalise_text(reference))

def token_f1(response, reference):
    a,b=normalise_text(response).split(),normalise_text(reference).split()
    return 2*sum((Counter(a)&Counter(b)).values())/(len(a)+len(b)) if a or b else 1.0

def numerical_match(response, reference, tolerance=1e-6):
    pattern=r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
    a,b=re.findall(pattern,str(response)),re.findall(pattern,str(reference))
    return float(bool(a) and len(a)==len(b) and all(math.isclose(float(v),float(w),rel_tol=0,abs_tol=tolerance) for v,w in zip(a,b)))

"""Reference-free evaluation routing scaffold.

Formal evaluators are intentionally separated by task type. This file does not
pretend semantic similarity is factual correctness. Provider/judge integrations
will be added in the next sprint.
"""


def select_evaluator(domain, evaluation_type="auto"):
    if evaluation_type and evaluation_type != "auto":
        return evaluation_type
    mapping = {
        "Coding": "functional_testing",
        "Logical Reasoning": "reasoning_validation",
        "Factual QA": "factual_verification",
        "Long-Form Writing": "llm_judge",
        "Data Analysis": "data_validation",
    }
    return mapping.get(domain, "llm_judge")


def evaluate_response(task, response_text, reference_answer=None, evaluation_type="auto"):
    """Return a transparent placeholder until formal evaluators are connected."""
    domain = task if isinstance(task,str) else task.domain
    evaluation_type = evaluation_type if isinstance(task,str) else task.evaluation_type
    method = select_evaluator(domain, evaluation_type)
    return {
        "evaluation_method_used": method,
        "ready_for_formal_use": False,
        "score": None,
        "notes": "Evaluator routing is configured; formal reference-free scoring is not connected yet.",
        "evaluation_details": {
            "domain": domain,
            "evaluation_type": evaluation_type,
            "response_length": len(response_text or ""),
        },
    }
