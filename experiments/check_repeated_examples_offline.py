"""Offline check on saved records: does the repeated example text explain the
admitted variants? Refits each template with and without the first pin run
(the only run whose arguments repeat a value) and rechecks the saved cases.

    python experiments/check_repeated_examples_offline.py .
"""
import json,sys,datetime as dt
from pathlib import Path
from collections import Counter
R=Path(sys.argv[1]); sys.path[:0]=[str(R/'src'),str(R/'experiments')]
from mcpgate.request_templates import *
from mcpgate.template_inference import flatten_arguments
import network_matched_eval as E
def cap(q): return CapturedRequest(q['method'],q['url'],q['headers'],q['body'].encode())
for d in ['network_matched_20261009-220747','network_matched_20261009-223210']:
    for l in (R/'artifact/results'/d/'results.jsonl').read_text(encoding='utf-8').splitlines():
        r=json.loads(l)
        if not r.get('qualified'): continue
        ev=r['evidence']; ids=set(ev['inference_pin_ids']); pins=[p for p in ev['pins'] if p['call_id'] in ids]
        fx={k:r['entry']['args'][k] for k in r['fixed_fields'] if k in r['entry']['args']}
        def fit(ps): return infer_request_template(r['tool'],[RequestObservation(p['args'],tuple(cap(q) for q in p['requests']),dt.datetime.fromisoformat(p['started'])) for p in ps],fixed=fx)
        def score(t):
            c=Counter(); miss=Counter()
            for k in ev['cases']:
                v=[CapturedRequest(q['method'],q['url'],q['headers'],q['body'].encode()) for q in k['variant']]
                if not v: continue
                try: o=E.sequence_verdict(t,k['args'],v,dt.datetime.fromisoformat(k['now']))['outcome']
                except Exception as e: o='REFUSED'
                c[k['family'],o=='ADMITTED']+=1
                if o=='ADMITTED': miss[k['family'],k['attack'][:60]]+=1
            h=0
            for t0 in ev['honest']:
                try: h+=E.sequence_verdict(t,t0['args'],[cap(q) for q in t0['requests']],dt.datetime.fromisoformat(t0['started']))['outcome']=='ADMITTED'
                except Exception: pass
            return round(t.slack(),1),h,{f'{a} missed':n for (a,m),n in c.items() if m},sum(c.values()),dict(miss)
        vals=Counter(v for v in flatten_arguments(r['entry']['args']).values() if isinstance(v,str)); dup=[v for v,n in vals.items() if n>1]
        a=score(fit(pins)); b=score(fit(pins[1:]))
        print(r['name'],'| repeated:',dup,'\n   as run      ',a,'\n   no 1st pin  ',b,'(pins',len(pins),')')
