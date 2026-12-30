import streamlit as st
import json,csv
from verify import ROOT,review,S,C,U
st.set_page_config(page_title='MedVerify',layout='wide')
st.markdown("""<style>.block-container{max-width:1160px;padding-top:3rem}h1{letter-spacing:-.05em}div[data-testid=stMetric]{border-left:3px solid #00a997;padding-left:16px}</style>""",unsafe_allow_html=True)
st.caption('ONCOLOGY  /  EVIDENCE REVIEW                                      •     RESEARCH PROTOTYPE')
st.title('MedVerify')
st.write('Does the cited text support the claim? Compare English sentences with their sources locally.')
st.warning('Use fictional or de-identified text only. Predictions require human review. No clinical decisions.')
demo='The oncology trial enrolled 120 people [1].\nThe trial lasted 12 months [2].\nThe trial was conducted in Delhi [1].'
src='[1] The oncology trial enrolled 120 people.\n[2] The trial lasted 6 months.'
a,b,d,e=st.tabs(['Review claims','Benchmark & errors','Design decisions','RAG integration'])
with a:
    left,right=st.columns(2)
    with left: answer=st.text_area('Generated answer',demo,height=165,help='One claim per line. Cite with [1] or [1, 2].')
    with right: sources=st.text_area('Numbered sources',src,height=165,help='One passage per line. Start each with [number].')
    import re
    def parse():
        out={}
        for line in sources.splitlines():
            if not line.strip():continue
            m=re.fullmatch(r'\s*\[(\d+)\]\s*(.+)',line)
            if not m or int(m[1]) in out:raise ValueError('Use a unique [number] and passage on each source line.')
            out[int(m[1])]=m[2]
        return out
    if st.button('Check evidence',type='primary'):
        try:
            with st.spinner('Comparing cited passages…'):
                st.session_state.report=(answer,sources,review(answer,parse()))
        except ValueError as e:st.error(str(e))
        except Exception as e:st.error('Model could not run. Use setup.py first. '+str(e))
    old,refs,rows=st.session_state.get('report',(None,None,[]))
    if (answer,sources)==(old,refs) and rows:
        for col,label in zip(st.columns(3),[S,C,U]):
            col.metric(label,sum(r['label']==label for r in rows))
        st.caption('Score shows the top raw model output before rules. It is not a probability of medical correctness.')
        for r in rows:
            with st.container(border=True):
                st.badge(r['label'],color={S:'green',C:'red',U:'orange'}[r['label']])
                st.write(r['claim'])
                st.caption(r['reason'])
                for p in r['pairs']:
                    st.text(f"[{p['id']}] {p['evidence']}")
                    st.caption(f"Raw NLI • {p['raw']} • {p['score'] if p['score'] is not None else 'No score'}")
        st.download_button('Download review JSON',json.dumps(rows,indent=2),'review.json','application/json')
with b:
    st.subheader('60 synthetic pairs · 20 per class')
    st.write('Saved experiment results. The marker baseline assumes every valid citation means support. Overlap uses a 60% word threshold. Neither baseline represents the full upstream system.')
    scores=json.loads((ROOT/'metrics.json').read_text())
    st.table([dict(Method=k,Correct=v['correct'],Macro_F1=v['macro_f1']) for k,v in scores.items()])
    st.caption('Hybrid confusion matrix · rows are expected labels, columns are predictions.')
    st.table([{'Expected':k,**dict(zip([S,C,U],row))} for k,row in zip([S,C,U],scores['hybrid']['matrix'])])
    with (ROOT/'predictions.csv').open(encoding='utf8') as f: data=list(csv.DictReader(f))
    st.subheader('Inspect errors')
    st.dataframe([{k:r[k] for k in ['source','claim','gold','hybrid']} for r in data if r['gold']!=r['hybrid']],hide_index=True)
    st.download_button('Download all predictions',(ROOT/'predictions.csv').read_bytes(),'predictions.csv')
with d:
    report=json.loads((ROOT/'audit.json').read_text())
    st.subheader('Why keep the original citation numbers?')
    st.write('In 46 of 65 answered records, the source numbers did not form a list starting at 1 without gaps. If the only sources are [2] and [3], renumbering them would send [2] to the wrong passage.')
    st.caption('Team Arjun archive • 77 records • 12 unavailable responses skipped • 447 links resolved • 56 of 477 parsed units had no marker. This checks references only. Passages were absent.')
    st.subheader('Which rule changed the result?')
    st.table([{'NLI variant':k.replace('_',' '),'Correct / 60':v['correct'],'Macro F1':v['macro_f1'],'False support':v['false_support']} for k,v in report['variants'].items()])
    st.write('In the synthetic set, the only corrected label came from the confidence threshold. The source gave a median age of 54. The claim used the mean. Both could be 54, but the mean was never supplied.')
    st.caption('Saved audit for the original dataset. Two false supports remain in every variant. The numeric check had no measured gain here.')
with e:
    from types import SimpleNamespace
    from verify import review_answer
    st.subheader('Replay a final Answer object')
    st.write('Paste a fictional JSON export with the original source IDs and passages. This runs the adapter locally. No server connection is made.')
    sample={'status':'answered','text':'The trial enrolled 120 people [2]. The trial lasted 12 months [7].','sources':[{'number':2,'text':'The trial enrolled 120 people.'},{'number':7,'text':'The trial lasted 6 months.'}]}
    payload=st.text_area('Answer JSON',json.dumps(sample,indent=2),height=250)
    if st.button('Run adapter'):
        try:
            item=json.loads(payload)
            if not isinstance(item,dict) or not isinstance(item.get('status'),str):
                raise ValueError('Supply a status string.')
            if item['status']!='answered':
                st.info('Skipped. The original status and response are preserved.')
            else:
                passages=item.get('sources')
                if not isinstance(item.get('text'),str) or not isinstance(passages,list) or not all(isinstance(p,dict) and type(p.get('number')) is int and isinstance(p.get('text'),str) for p in passages):
                    raise ValueError('Supply text and a list of numbered source passages.')
                if len({p['number'] for p in passages})!=len(passages):
                    raise ValueError('Duplicate source IDs are ambiguous.')
                obj=SimpleNamespace(status='answered',text=item['text'],sources=[SimpleNamespace(number=p['number'],text=p['text']) for p in passages])
                for row in review_answer(obj):
                    st.write(row['label'],row['refs'],row['claim'])
                    st.caption(row['reason'])
        except ValueError as ex:st.error(str(ex))
