# Which evidence supports this sentence?

A valid citation answers one question. Does the reference exist? The next question is whether the referenced text supports the claim. MedVerify adds this second check after the original answer is complete.

## 1. Preserve the source ID

Suppose retrieval returns seven passages and the final answer cites only [2] and [7]. The upstream pipeline can return those two sources with their original numbers. Looking up [2] by position would select the second passage, which is actually [7]. MedVerify builds a dictionary keyed by Source.number. A missing ID triggers review.

We tested how often this distinction matters using [Team Arjun's archived responses](https://github.com/viren711/healthathon/blob/566206f7727493907e6541fa510664062fc4b52d/eval/questions_results.jsonl). Of 77 records, 12 had status not_available and were skipped. In **46 of 65 answered records**, the IDs differed from a consecutive sequence starting at 1. This measures exposure to a positional indexing error. The upstream app was never shown to have that bug.

The parser produced 477 sentence-like units. It resolved all 447 distinct within-unit citation links to listed references. Another 56 units contained no marker. These can include headings or lead-ins. Counting them as hallucinations would overstate the evidence. The archive contains page references without the text needed to score entailment.

## 2. Select a check for each question

| Decision | Alternative considered | Reason and trade-off |
|---|---|---|
| Review after generation | Change retrieval ranking | Retrieval selects useful passages. The final sentence can still reverse a comparison. A downstream check can inspect that wording and preserve existing refusals. |
| Check the cited passage | Search all passages for the closest match | A different passage could support the sentence while the displayed citation is wrong. The stricter check can miss support distributed across sources. |
| DeBERTa NLI | Token overlap | “The study included children” shares words with “The study excluded children.” NLI distinguishes support, contradiction and missing information. Word overlap alone cannot identify the direction. |
| Local quantized ONNX | Hosted LLM judge or fine-tuning | CPU inference avoids sending passages to another API and needs no new training set. This choice reflects deployment constraints. There was no head-to-head model comparison against hosted judges or other NLI checkpoints. |
| Review uncertain pairs | Always use the highest score | A weak top label can overstate the evidence. The 0.65 threshold is exploratory. It can suppress correct answers, and high scores can still be wrong. |
| Review numbers separately | Trust a fluent sentence | Missing numeric strings are easy to flag. This simple check misses swapped values and can flag valid conversions. It cannot establish contradiction by itself. |

## 3. Isolate the effect of each rule

The same 60 synthetic pairs were scored in all four runs. Each variant starts with the same pretrained model. False support means a contradictory or unknown claim was marked supported.

| Variant | Correct | Macro F1 | False support |
|---|---:|---:|---:|
| Raw NLI | 49 | 0.816 | 2 |
| NLI + numeric check | 49 | 0.816 | 2 |
| NLI + confidence threshold | 50 | 0.833 | 2 |
| Current combined logic | 50 | 0.833 | 2 |

Only pair 33 changed. The passage gave a **median** age of 54. The claim said the **mean** was 54. The mean could equal 54, but the passage does not establish it. Raw NLI predicted contradiction with a top score of 0.444. The threshold sent it to insufficient evidence.

The numeric check showed no gain here. In case 7, May had 32 scans and June had 18. The claim assigned 32 to June. Both numbers were present, so the rule missed the error. A follow-up experiment could compare (month, count) pairs on new examples with swapped dates, repeated values and valid paraphrases. A one-example change on a small synthetic set cannot establish clinical benefit.

## 4. Reproduce and demonstrate

1. Follow the [setup instructions](README.md). Run python test_verify.py and python test_app.py.
2. Download the [pinned JSONL file](https://raw.githubusercontent.com/viren711/healthathon/566206f7727493907e6541fa510664062fc4b52d/eval/questions_results.jsonl) outside the repo. Run `python audit.py /path/to/questions_results.jsonl` to regenerate [audit.json](audit.json) using the original predictions.csv inputs and gold labels.
3. In **RAG integration**, run the fictional Answer JSON. Change [7] to [3] in the claim only. The missing ID should be flagged. Set status to safety to see the bypass.
4. In **Design decisions**, compare the four variants. In **Benchmark & errors**, show the month swap.

The archive test exercises parsing and ID resolution. The JSON replay exercises the local adapter with actual NLI inference on fictional text. The upstream live server remains unchanged. No archived clinical answers or textbooks are bundled.
