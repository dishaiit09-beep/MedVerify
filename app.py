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
a,b=st.tabs(['Review claims','Benchmark & errors'])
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
