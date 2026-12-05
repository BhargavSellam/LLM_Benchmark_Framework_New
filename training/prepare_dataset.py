"""Convert independently reviewed JSONL records to prompt-grouped SFT splits."""
import argparse, json, random, pathlib
KEYS = ['correctness','relevance','completeness','coherence','clarity','instruction_following']
p=argparse.ArgumentParser(); p.add_argument('input'); p.add_argument('--output',default='training/data'); args=p.parse_args()
groups={}
for line in pathlib.Path(args.input).read_text(encoding='utf-8').splitlines():
    if not line.strip(): continue
    r=json.loads(line)
    if r.get('label_status')!='human_reviewed': raise ValueError('Only human-reviewed labels accepted')
    scores=r['scores']; assert all(type(scores[k]) is int and 0<=scores[k]<=5 for k in KEYS)
    prompt=r['prompt'].strip(); answer=r['candidate_response'].strip()
    if not prompt or not answer: raise ValueError('Empty input')
    from benchmark.prompts.judge_prompt import build_judge_prompt
    target={'responses':{'A':scores}}
    groups.setdefault(' '.join(prompt.casefold().split()),[]).append({'messages':[{'role':'user','content':build_judge_prompt('Domain: '+r['domain']+'\nTask: '+prompt,{'A':answer})},{'role':'assistant','content':json.dumps(target)}]})
keys=sorted(groups); random.Random(42).shuffle(keys)
if len(keys)<10: raise ValueError('At least ten distinct prompts required for three splits; substantially more recommended')
a=int(len(keys)*.8); b=int(len(keys)*.9); out=pathlib.Path(args.output); out.mkdir(parents=True,exist_ok=True)
for name, subset in [('train',keys[:a]),('validation',keys[a:b]),('test',keys[b:])]:
    rows=[r for k in subset for r in groups[k]]; (out/(name+'.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8'); print(name,len(rows))
