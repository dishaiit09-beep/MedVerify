"""English sentence review. No patient data or network calls."""
import re, math
from pathlib import Path
from functools import lru_cache
ROOT=Path(__file__).resolve().parent
S,C,U='Supported','Contradicted','Insufficient evidence'
MARK=r'\[(\d+(?:\s*,\s*\d+)*)\]'

@lru_cache(maxsize=1)
def model():
    import onnxruntime as ort
    from tokenizers import Tokenizer
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=2
    session=ort.InferenceSession(str(ROOT/'model/model_quantized.onnx'),opts,providers=['CPUExecutionProvider'])
    return Tokenizer.from_file(str(ROOT/'model/tokenizer.json')),session

def predict(evidence,claim):
    import numpy as np
    tok,session=model()
    pair=tok.encode(evidence,claim)
    if len(pair.ids)>512: return U,None
    data=dict(input_ids=pair.ids,attention_mask=pair.attention_mask,token_type_ids=pair.type_ids)
    logits=session.run(None,{i.name:np.array([data[i.name]],dtype=np.int64) for i in session.get_inputs()})[0][0]
    weights=[math.exp(float(x-max(logits))) for x in logits]
    return [C,S,U][weights.index(max(weights))],round(max(weights)/sum(weights),3)

def units(text):
    # Move trailing markers left, without merging separate lines.
    for line in text.splitlines():
        line=re.sub(r'([.!?])\s*((?:\[\d+(?:,\s*\d+)*\]\s*)+)',r' \2\1 ',line)
        for part in re.split(r'(?<=[.!?])\s+',line.strip()):
            refs=list(dict.fromkeys(int(n) for group in re.findall(MARK,part) for n in group.split(',')))
            claim=re.sub(MARK,'',part).strip().rstrip('.!? ').strip()
            if claim: yield claim,refs

def numbers(t):
    return set(re.findall(r'\d+(?:\.\d+)?%?',t))

def review(answer,sources,engine=predict):
    rows=[]
    for claim,refs in units(answer):
        missing=[i for i in refs if not sources.get(i,'').strip()]
        pairs=[]
        for i in refs:
            if i in missing: continue
            passage=sources[i]
            raw,score=engine(passage,claim)
            extra=sorted(numbers(claim)-numbers(passage))
            label=raw
            reason='NLI prediction'
            if score is None: reason='Pair exceeds 512 tokens. Shorten source.'
            elif extra:
                reason='Unmatched number or percentage: '+', '.join(extra)
                if raw==S: label=U
            elif score<0.65: label=U; reason='Low model score'
            pairs.append(dict(id=i,evidence=passage,raw=raw,score=score,label=label,reason=reason))
        labels={p['label'] for p in pairs}
        if not refs: label,why=U,'Missing citation'
        elif missing: label,why=U,'Unknown source '+str(missing)
        elif len(labels)>1: label,why=U,'Sources disagree or offer uneven support'
        else: label,why=pairs[0]['label'],' / '.join(dict.fromkeys(p['reason'] for p in pairs))
        rows.append(dict(claim=claim,refs=refs,label=label,reason=why,pairs=pairs))
    return rows

def review_answer(result):
    """Adapter for viren711/healthathon rag.pipeline.Answer."""
    if result.status!='answered': return []
    return review(result.text,{s.number:s.text for s in result.sources})
