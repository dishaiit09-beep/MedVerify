# MedVerify | Citation review for oncology Q&A


English research prototype for the IIT Bombay AI/ML theme project. Independent extension inspired by Team Arjun’s [Doctor Knowledge & Productivity Assistant](https://github.com/viren711/healthathon). Their RAG, retrieval, clinical content and app are prior work. This package implements post-generation evidence review. It does not modify their server.

## Design and evaluation
[Read the design decisions, 77-record citation audit and four-way experiment](DESIGN.md). Open **RAG integration** to replay an Answer object locally and **Design decisions** to inspect the results.

## Run
1. Extract the ZIP. For an immediate offline replay, open MedVerify_Demo.html in a browser. It shows saved predictions only.
2. For new claims, use 64-bit Python 3.12 and double-click Start_Windows.bat. First launch needs internet for packages and about 173 MiB of model assets from Hugging Face. Keep the terminal open. If prompted for a Streamlit email, leave it blank. No paid keys, GPU, PyTorch, voice credits or original textbook index needed.
3. Press Check evidence. Compare the three outputs. Change 12 months to 6 months, rerun, then remove [2] and rerun. Use only fictional text. Exported JSON includes the passages.
4. If setup fails, open a terminal in this folder and use the commands below. Use a fresh virtual environment if a dependency conflicts.

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python setup.py
    .venv\Scripts\python -m streamlit run app.py --server.address localhost

On Linux/macOS use python3.12 instead of py -3.12 and .venv/bin/python for subsequent commands. Tested here on Linux with Python 3.12. Windows launcher has not been run on a Windows machine.

## How it works
- verify.py splits at line breaks and common sentence boundaries, reads [1] and [1, 3] markers and looks up original source numbers. Prefer one simple claim per line. Compound statements, abbreviations and complex citation styles can confuse the parser.
- The passage is the premise and the claim is the hypothesis. The pretrained [DeBERTa NLI classifier](https://huggingface.co/cross-encoder/nli-deberta-v3-small) runs locally via [Xenova's quantized ONNX conversion](https://huggingface.co/Xenova/nli-deberta-v3-small). No training or fine-tuning. setup.py checks the downloaded model, tokenizer and label configuration against hashes.txt.
- Missing citations, unresolved sources, mixed source labels and pairs over 512 tokens go to insufficient evidence. A raw support prediction with an unseen numeric string is downgraded. With no unmatched number, scores below 0.65 abstain. This threshold is a heuristic. Scores are uncalibrated. A contradiction is a review signal, not proof.
- This verifies textual consistency only. A source can itself be wrong. No multilingual support, clinical validation, server integration or real patient testing.

## Reproduce
With the virtual environment active, run python test_verify.py, python evaluate.py, then python preview.py from this directory. The last two regenerate predictions.csv, metrics.json and the offline replay. The replay narrative is specific to this 60-case run. Update its static summary if changing the data. Use the app's benchmark tab for updated metrics.

cases.txt contains 20 synthetic passages with three designed claims each in supported, contradicted, insufficient order. No independent clinical annotation. Each claim gets a valid marker. A marker-only proxy therefore always predicts support. A second proxy predicts support at >=60% claim token coverage and insufficient otherwise. Neither measures the full upstream app. The two NLI methods use identical pairs. Macro F1 averages the per-class F1 scores equally.

| Method | Correct / 60 | Macro F1 |
|---|---:|---:|
| Marker proxy | 20 | 0.167 |
| Token overlap | 23 | 0.317 |
| Raw NLI | 49 | 0.816 |
| NLI with rules | 50 | 0.833 |

One extra correct example is a small exploratory difference. Two of 20 contradictions were wrongly labelled supported. In case 7 the correct numbers were tied to the wrong month. In case 15 the larger group was reversed. Number matching alone cannot bind values to entities. Review the ten errors in the app. Do not extrapolate to patient safety.

## Integration point
Use a separate development checkout with compatible dependencies and the MedVerify folder at the repo root. In that checkout, change the app import only if moving app.py. Immediately after obtaining the final Answer object, the caller can run

    from MedVerify.verify import review_answer
    rows = review_answer(result)
    if rows:
        st.json(rows)

The adapter consumes result.status, result.text, and each source's number and text. Non-answered outputs are skipped so existing safety messages remain unchanged. Tested on a matching mock object only. Keep the original answer and review panel separate. No server credentials or protected books included.
