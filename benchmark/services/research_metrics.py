"""Independent checks and paired statistics; no execution of untrusted code."""
import math
import re
from statistics import mean


def verify(text, config):
    method = config.get('verification')
    if method == 'exact' and isinstance(config.get('expected'), str):
        return {'method': method, 'score': 100 * (text.strip().casefold() == config['expected'].strip().casefold())}
    if method == 'numeric':
        try:
            expected = float(config['expected']); actual = float(text.strip())
            tolerance = float(config.get('tolerance', 1e-6))
            if not all(map(math.isfinite, (expected, actual, tolerance))) or tolerance < 0: raise ValueError()
            return {'method': method, 'score': 100 * (abs(expected-actual) <= tolerance)}
        except (ValueError, TypeError, KeyError):
            return {'method': method, 'score': None, 'note': 'Numeric answer or reference could not be parsed'}
    if method == 'word_count' and isinstance(config.get('minimum'), int) and isinstance(config.get('maximum'), int):
        count = len(re.findall(r'\b\w+\b', text))
        return {'method': method, 'score': 100 * (config['minimum'] <= count <= config['maximum']), 'note': 'Constraint compliance only, not factual correctness'}
    return {'method': 'unavailable', 'score': None, 'note': 'No supported independent reference check'}


def paired_statistics(rows):
    from scipy.stats import friedmanchisquare, wilcoxon, spearmanr
    from itertools import combinations
    grouped = {}
    for row in rows:
        if row['quality'] is not None:
            grouped.setdefault(row['task'], {}).setdefault(row['model'], []).append(row['quality'])
    models = sorted({r['model'] for r in rows})
    complete = [g for g in grouped.values() if all(m in g for m in models)]
    result = {'matched_tasks': len(complete), 'models': models, 'friedman_p': None, 'pairs': []}
    if len(complete) < 2 or len(models) < 2: return result
    arrays = [[mean(g[m]) for g in complete] for m in models]
    if len(models) >= 3:
        p = float(friedmanchisquare(*arrays).pvalue)
        result['friedman_p'] = p if math.isfinite(p) else None
    for i,j in combinations(range(len(models)),2):
        a,b=arrays[i],arrays[j]
        p=1.0 if a==b else float(wilcoxon(a,b).pvalue)
        result['pairs'].append({'a':models[i],'b':models[j],'p':p,'mean_difference':mean(x-y for x,y in zip(a,b))})
    running=0
    for k,pair in enumerate(sorted(result['pairs'],key=lambda x:x['p'])):
        running=max(running,min(1,pair['p']*(len(result['pairs'])-k))); pair['holm_p']=running
    return result
