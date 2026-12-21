# Midstone 8 - Final Evaluation Candidate

This is a proposed reconciliation, not the original Phase 5 results file. It preserves all original SQL and RAG rows and substitutes only the 15 Agent rows from the isolated trace repair run.

## Method

The evaluation used 45 cases from `test_set.json`: 15 SQL, 15 RAG, and 15 Agent. The model recorded in `results.json` is `llama3.2:3b`.

- **SQL correctness:** The runner compares the value returned by the SQL assistant (`answer_value`) with the test case's expected value. Numeric values pass when their absolute difference is at most 0.01; other values are compared as trimmed, case-insensitive strings. The gold SQL is a test reference and is not used as the assistant's answer. SQL groundedness is recorded as `null`.
- **RAG correctness:** The answer must be non-empty and its refusal flag must match `should_refuse`. For answerable cases, every expected number must appear in the answer within 0.01 and every expected source filename must appear among the cited source filenames. Refusal cases are scored on matching refusal behavior and a non-empty response.
- **Agent correctness:** All required tool names must appear in the recorded execution trace, the report's returned source list must meet `min_sources`, and the LLM judge must return `true` for relevance, completeness, and factual support against the actual tool outputs. A judge error is recorded and does not pass correctness.
- **Groundedness:** For RAG, every cited filename must also be in the documents retrieved for that case. For Agent, every URL cited in the final report, after URL normalization, must be present in the actual tool outputs. This checks source presence, not whether every sentence is supported. SQL groundedness is not applicable.
- **Latency:** `latency_ms` is wall-clock time around the component evaluation. It includes the research-agent judge call because the judge runs within that evaluation. Average latency is the arithmetic mean. p95 uses nearest rank: sort the latencies and select position `ceil(0.95 ? n)`, counting from one.
- **Tokens:** Input and output counts are taken from provider-reported response usage metadata captured by the client/runner; this run has counts for all 45 cases. The totals are 168,447 input and 26,245 output tokens. The runner records unavailable counts as unavailable rather than estimating them.
- **Cost:** Local Ollama inference is priced at USD 0. For a configured paid model, the runner applies configured input/output USD rates per million tokens: `(tokens_in ? input_rate + tokens_out ? output_rate) / 1,000,000`. This run records USD 0.00 total. If rates or usage are unavailable, the runner records zero with a cost note rather than claiming an estimated charge.
- **Langfuse:** The runner creates a separate root trace for each case and verifies its ID and case/component metadata after delivery. The trace records the case input, evaluation output, model, latency, and token usage when available. It writes Boolean `correct` and, when applicable, `grounded` scores. The tracing summary reports 45 expected traces, 45 unique verified IDs, and no failed case IDs; content completeness remains unconfirmed for the cases listed below.

## Results

Original Phase 5 scored SQL 14/15, RAG 10/15, and Agent 12/15. This candidate keeps the SQL/RAG rows unchanged and uses the repaired Agent rerun; its Agent score is also 12/15, with different case outcomes.

| part | cases | correctness | groundedness | avg_latency_ms | p95_latency_ms | total_cost_usd |
|---|---:|---:|---:|---:|---:|---:|
| sql | 15 | 93.3% | - | 4587.5 | 9572 | 0.000000 |
| rag | 15 | 66.7% | 100.0% | 10129.3 | 47741 | 0.000000 |
| agent | 15 | 80.0% | 100.0% | 85159.5 | 293349 | 0.000000 |

Overall candidate: 36/45 correct (80.0%). Token totals: 168,447 input and 26,245 output. Total cost: USD 0.000000.
Agent reconciliation: 15/15 IDs matched; 13/15 correctness values unchanged. Changed correctness: agent-09, agent-14. Original Agent average latency 97101.5 ms; repaired Agent average latency 85159.5 ms.

### Agent row-by-row comparison

| case | correct original -> repair | grounded original -> repair | latency_ms original -> repair | tokens_in original -> repair | tokens_out original -> repair | cost original -> repair | tools/sources original -> repair | judge dimensions original -> repair | repair trace verified |
|---|---|---|---:|---:|---:|---:|---:|---|---|
| agent-01 | True -> True | True -> True | 65251 -> 73047 | 6896 -> 6896 | 1570 -> 1570 | 0.0000 -> 0.0000 | 2/10 -> 2/10 | 1/1/1 -> 1/1/1 | True |
| agent-02 | True -> True | True -> True | 65351 -> 77515 | 7595 -> 7595 | 1457 -> 2098 | 0.0000 -> 0.0000 | 2/10 -> 2/10 | 1/1/1 -> 1/1/1 | True |
| agent-03 | False -> False | True -> True | 78643 -> 74931 | 8235 -> 8235 | 1863 -> 1911 | 0.0000 -> 0.0000 | 3/14 -> 3/14 | 1/0/1 -> 1/0/1 | True |
| agent-04 | False -> False | True -> True | 302045 -> 293349 | 4543 -> 4543 | 731 -> 1104 | 0.0000 -> 0.0000 | 2/10 -> 2/10 | 0/0/0 -> 0/0/0 | True |
| agent-05 | True -> True | True -> True | 88644 -> 80000 | 9938 -> 9938 | 1894 -> 1878 | 0.0000 -> 0.0000 | 3/15 -> 3/15 | 1/1/1 -> 1/1/1 | True |
| agent-06 | True -> True | True -> True | 101804 -> 101635 | 15978 -> 15944 | 1966 -> 2216 | 0.0000 -> 0.0000 | 4/13 -> 4/13 | 1/1/1 -> 1/1/1 | True |
| agent-07 | True -> True | True -> True | 84795 -> 77137 | 9464 -> 9464 | 1763 -> 1691 | 0.0000 -> 0.0000 | 3/11 -> 3/11 | 1/1/1 -> 1/1/1 | True |
| agent-08 | True -> True | True -> True | 95619 -> 86119 | 10218 -> 10218 | 1480 -> 1597 | 0.0000 -> 0.0000 | 4/14 -> 4/14 | 1/1/1 -> 1/1/1 | True |
| agent-09 | True -> False | True -> True | 97599 -> 20427 | 9579 -> 2155 | 2137 -> 322 | 0.0000 -> 0.0000 | 3/19 -> 6/18 | 1/1/1 -> 1/0/1 | True |
| agent-10 | True -> True | True -> True | 105608 -> 59574 | 14591 -> 6224 | 2129 -> 1532 | 0.0000 -> 0.0000 | 4/17 -> 2/10 | 1/1/1 -> 1/1/1 | True |
| agent-11 | True -> True | True -> True | 74130 -> 65477 | 6184 -> 6184 | 1796 -> 1785 | 0.0000 -> 0.0000 | 2/10 -> 2/10 | 1/1/1 -> 1/1/1 | True |
| agent-12 | True -> True | True -> True | 63126 -> 56843 | 6261 -> 6261 | 1415 -> 1415 | 0.0000 -> 0.0000 | 2/9 -> 2/9 | 1/1/1 -> 1/1/1 | True |
| agent-13 | True -> True | True -> True | 82357 -> 78263 | 10408 -> 10408 | 1474 -> 1600 | 0.0000 -> 0.0000 | 3/16 -> 3/16 | 1/1/1 -> 1/1/1 | True |
| agent-14 | False -> True | True -> True | 65891 -> 69236 | 11110 -> 9877 | 410 -> 1429 | 0.0000 -> 0.0000 | 4/16 -> 3/17 | 1/0/1 -> 1/1/1 | True |
| agent-15 | True -> True | True -> True | 85659 -> 63840 | 6218 -> 6218 | 1705 -> 1708 | 0.0000 -> 0.0000 | 2/10 -> 2/10 | 1/1/1 -> 1/1/1 | True |

## Failures

The nine incorrect cases fall into the following evidence-backed groups. ?Likely reason? is limited to what the stored outputs and implementation show; where they do not identify the underlying cause, that uncertainty is stated.

| Root-cause group | Cases | Observed result and example | Likely reason / confidence | Specific improvement |
|---|---|---|---|---|
| SQL returned the wrong entity field | `sql-13` | The question asks for the highest-value customer. The expected value is `Colombo Spice Gourmet (Pvt) Ltd`; the assistant returned `C123`. The captured query selected `customer_id`, while the gold query selected `company_name`. | The generated query/result field identifies the customer by ID instead of returning the requested customer name. This is directly supported by the captured SQL and answer. | Add a semantic result-field check for entity questions and include regression coverage requiring a customer name, not only its ID, for this query. |
| RAG omitted a required policy deadline / confused two timelines | `rag-02`, `rag-11` | Both cases require `21` days. `rag-02` explains claim steps and cites `Expenses_Policy.pdf` but omits the 21-day submission deadline. `rag-11` answers ?10 working days,? which the policy uses for Finance reimbursement after approval, not the 21-day employee submission deadline. | The relevant policy was retrieved and cited, so the evidence points to answer extraction/completeness and distinguishing adjacent timelines, not a missing document. | Extract policy facts into separate fields (submission deadline, approval, payment timeline) and check every requested/expected number before returning the answer. |
| RAG refused despite retrieved supporting policy | `rag-06` | Expected: answerable, 26 weeks, cite `Leave_Policy.pdf`. The assistant said the information was not in the documents and refused; `Leave_Policy.pdf` was in the retrieved list. The policy states maternity leave is 26 weeks. | The evidence shows a false refusal after retrieval of the supporting file. It does not establish whether the cause was chunk selection, context construction, or answer-generation behavior. | Add a retrieval/context assertion for the relevant policy passage and a regression test that requires the 26-week answer with the policy citation rather than refusal. |
| RAG answered only part of multi-policy questions | `rag-12`, `rag-15` | `rag-12` returned the 90-day password interval and cited only `IT_Security_Policy.pdf`, omitting the expected 45-day wholesale credit term from `Customer_Credit_Policy.pdf`. `rag-15` returned the 30-day supplier payment term, omitting the 3-day work-from-home limit and Rs. 2,000 gift limit and their policy citations. The relevant documents were in each retrieved list. | Both questions combine facts from multiple documents; the answerer returned one fact/citation and left the others out. | Decompose compound questions into subquestions, retrieve or map one source per fact, and require a completeness checklist and citations for every sub-answer. |
| Agent report generation/validation did not produce a complete report | `agent-03`, `agent-04` | Both reports explicitly say `INCOMPLETE` and present no research findings. `agent-03` records a report-generation `ValueError`; `agent-04` records `OpenAITimeoutError`. Their required tools were invoked and source-count thresholds were met, but the judge marked report completeness false. | The stored error types establish validation failure and timeout, respectively. For `agent-03`, the exact validation rule that raised `ValueError` is not present in the result, so the specific trigger is unknown. | Preserve structured validation diagnostics; retry transient generation timeouts; then use a constrained, source-backed fallback report and rerun the judge before marking complete. |
| Agent research report blocked after a tool response error | `agent-09` | The trace includes SerpAPI results, but repeated Wikipedia calls failed with `JSONDecodeError`. The final report says the research could not be completed and provides no analysis; the judge marked it incomplete. Both required tool names appear in the trace, so this is not a missing-invocation failure. | The recorded Wikipedia parse failures and incomplete report are direct evidence. Why the available search evidence was insufficient for the report generator is not fully established by the result. | Make the Wikipedia adapter tolerant of malformed responses with bounded retries, keep per-tool status explicit, and ensure the report builder either synthesizes a properly qualified answer from usable returned evidence or clearly records why it cannot. |


## Langfuse

- Langfuse observability is integrated into the evaluation runner.
- Each evaluation case was assigned a separate trace; 45 unique Langfuse trace IDs were verified.
- Traces recorded evaluation outputs and correctness/groundedness scores.
- Agent callback tracing isolation was fixed and verified with sequential-case regression tests and the repaired Agent trace checks.
- Some trace-content completeness checks remain unconfirmed, as detailed below.

- Candidate contains 45/45 verified trace IDs, all unique.
- Repaired Agent run: 15/15 IDs were read back from Langfuse with matching case/component metadata.
- Metadata-only Agent trace checks confirmed one matching closed root per case, generation observations in every case trace, tool observation counts matching recorded calls, latency metadata matching the result rows, and observation timestamps within each root span.
- No prompts, responses, documents, or raw trace content were fetched for this reconciliation.

## Callback isolation fix

The runner now creates a fresh Langfuse CallbackHandler and callback-bound model clone inside each Agent case root, then restores the base model in a finally block. This removes the reused first-case trace context. The regression suite exercised three sequential cases, including a failure followed by a successful case.

## Remaining completeness limitations

- SQL-10: Cloud metadata shows a matching closed root and four ended observations (two generations and two spans); latency metadata matches. Content fields were not requested, so the content-completeness flag remains false.
- RAG-14: Cloud metadata shows a matching closed root and three ended observations (generation, retriever, span); latency metadata matches. Content fields were not requested, so the content-completeness flag remains false.
- Repaired Agent rows retain unconfirmed content flags for: agent-04, agent-05, agent-07, agent-15. Trace IDs and observation metadata are verified, but no raw content verification is claimed.
- The historical SQL-01 result was replaced in Phase 5 and is not reconstructed here. The separate smoke verification file remains preserved.

## Conclusions

The current reconciled evaluation is **36/45 correct (80.0%)**: SQL 14/15 (93.3%), RAG 10/15 (66.7%), and Agent 12/15 (80.0%). All reported component statistics, token totals, and zero local-inference cost are retained from `results.json`. Evaluation completeness remains **false** because trace-content checks for SQL-10, RAG-14, agent-04, agent-05, agent-07, and agent-15 are unconfirmed; their IDs/metadata verification does not establish content completeness.

**Prioritize RAG first.** It has the lowest correctness and five of the nine failures. The failures cluster around omitted facts, confusion between claim submission and reimbursement deadlines, false refusal, and multi-document questions answered only in part. Improve decomposition and fact-to-source coverage, then require a check that each requested fact and its citation appears before returning an answer.

- **SQL:** Fix entity selection for `sql-13` so customer questions return a business-readable name when that is what the question requests. Add a regression assertion over the assistant's returned field/value as well as its numeric query behavior.
- **RAG:** Add targeted regression cases for the 21-day claim-submission deadline, the separate 10-working-day reimbursement timeline, the 26-week maternity entitlement, and both compound multi-policy questions. Measure number coverage, expected citations, refusal match, and retrieval-grounded citations independently.
- **Agent:** Improve report-generation validation diagnostics and timeout handling. Preserve usable tool evidence across failures, generate a complete evidence-linked report when possible, and retain explicit incomplete status when it is not. Recheck citation URLs against tool outputs and judge relevance, completeness, and factual support.

For the next evaluation, rerun the unchanged 45-case test set with the same scoring rules and configured model; compare per-case results, not only aggregate percentages. Confirm the nine targeted regressions, ensure newly delivered Langfuse trace IDs are unique and verified with case metadata/scores, recompute latency/token/cost statistics from that run's results file, and leave `evaluation_complete` false unless every required completeness check has supporting evidence.
