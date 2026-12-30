"""Each line contains a synthetic premise, supported, contradicted and unknown claims."""
from verify import *
import csv,json,time
labels=[S,C,U]
def metrics(y,p):
    m=[[sum(a==i and b==j for a,b in zip(y,p)) for j in labels] for i in labels]
    f=[]
    for i in range(3):
        f.append(2*m[i][i]/max(1,sum(m[i])+sum(r[i] for r in m)))
    return dict(correct=sum(a==b for a,b in zip(y,p)),n=len(y),macro_f1=round(sum(f)/3,3),matrix=m)
if __name__=='__main__':
    model()
    data=[]
    for line in (ROOT/'cases.txt').read_text(encoding='utf8').splitlines():
        source,*claims=line.split('|')
        assert len(claims)==3
        for gold,claim in zip(labels,claims):
            start=time.perf_counter()
            row=review(claim+' [1]',{1:source})[0]
            ms=round(1000*(time.perf_counter()-start),1)
            tokens=lambda x:set(re.findall(r'\w+',x.lower()))
            overlap=len(tokens(claim)&tokens(source))/len(tokens(claim))
            data.append(dict(source=source,claim=claim,gold=gold,marker=S,overlap=S if overlap>=.6 else U,nli=row['pairs'][0]['raw'],hybrid=row['label'],reason=row['reason'],ms=ms))
    with (ROOT/'predictions.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]))
        w.writeheader();w.writerows(data)
    results={k:metrics([r['gold'] for r in data],[r[k] for r in data]) for k in ['marker','overlap','nli','hybrid']}
    print(results)
    (ROOT/'metrics.json').write_text(json.dumps(results,indent=2))
