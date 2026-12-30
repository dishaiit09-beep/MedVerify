"""Measure reference routing on archived outputs and isolate rule effects."""
import json, csv, sys, re
from collections import Counter
from pathlib import Path
from verify import ROOT, S, U, units, predict, numbers, review
from evaluate import metrics

def archive(path):
    totals=Counter()
    statuses=Counter()
    for line in Path(path).read_text(encoding='utf8').splitlines():
        item=json.loads(line)
        statuses[item['status']]+=1
        if item['status']!='answered':
            continue
        ids={int(m[1]) for ref in item['references'] if (m:=re.match(r'\[(\d+)\]',ref))}
        parsed=list(units(item['response']))
        totals['parsed_units']+=len(parsed)
        totals['units_without_marker']+=sum(not refs for _,refs in parsed)
        totals['unit_reference_links']+=sum(len(refs) for _,refs in parsed)
        totals['unresolved_links']+=sum(i not in ids for _,refs in parsed for i in refs)
        totals['answers_with_sparse_ids']+=ids!=set(range(1,len(ids)+1))
    return dict(status_counts=dict(statuses),**totals)

def compare():
    variants={'raw':[], 'number_only':[], 'threshold_only':[], 'current':[]}
    gold=[]
    changed=[]
    with (ROOT/'predictions.csv').open(encoding='utf8') as f:
        for i,row in enumerate(csv.DictReader(f),1):
            gold.append(row['gold'])
            text,claim=row['source'],row['claim'].rstrip('.!? ')
            pair=review(claim+' [1]',{1:text})[0]['pairs'][0]
            raw,score=pair['raw'],pair['score']
            variants['raw'].append(raw)
            variants['number_only'].append(U if raw==S and numbers(claim)-numbers(text) else raw)
            variants['threshold_only'].append(U if score is None or score<.65 else raw)
            variants['current'].append(pair['label'])
            if raw!=pair['label']:
                changed.append(dict(row=i,score=score,reason=pair['reason'],gold=row['gold'],before=raw,after=pair['label']))
    return {k:dict(**metrics(gold,p),false_support=sum(a!=S and b==S for a,b in zip(gold,p))) for k,p in variants.items()},changed

if __name__=='__main__':
    scores,changes=compare()
    result=dict(archive=archive(sys.argv[1]),variants=scores,changes=changes)
    (ROOT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
