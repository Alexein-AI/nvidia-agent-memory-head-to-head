# nvidia-agent-memory-head-to-head

Every answer, verdict and token count of our head-to-head on NVIDIA's Agent Memory Benchmark: Alexein against
NVIDIA's agentic RAG on NVIDIA's own runner, accounting proxy and grader, with the same answering models, the same
embedding model and the same model endpoint.

The write-up is on our blog:
[Alexein against NVIDIA's agent memory benchmark: the full head-to-head, every token counted](https://alexein.ai/blog/nvidia-agent-memory-benchmark-head-to-head).

## Results

| Run | Corpus | Right | Accuracy | Answer tokens a question, all models | Answering model only, a question | Ingestion tokens | Cost |
|---|:-:|--:|--:|--:|--:|--:|--:|
| Alexein, Nemotron 3 Ultra | A | 176/186 | **94.6%** | 19,677 | 2,005 | 1,057,547 | $0.80 |
| NVIDIA agentic RAG, Nemotron 3 Ultra | A | 151/186 | 81.2% | 14,569 | 14,526 | 169,780 | $1.22 |
| Alexein, GPT-4o | A | 167/186 | **89.8%** | 22,173 | 1,299 | 832,218 | $2.74 |
| NVIDIA agentic RAG, GPT-4o | A | 145/186 | 78.0% | 11,838 | 11,789 | 169,780 | $5.51 |
| NVIDIA self model, Nemotron 3 Ultra (NVIDIA's published run) | A | 169/186 | 90.9% | 241,240 | 241,240 | 182,760,709 | not published |
| NVIDIA agentic RAG, Nemotron 3 Ultra (NVIDIA's published run) | A | 154/186 | 82.8% | 14,509 | 14,466 | 169,852 | not published |
| Alexein, Nemotron 3 Ultra | B | 79/96 | **82.3%** | 17,944 | 1,750 | 438,021 | $0.35 |
| NVIDIA agentic RAG, Nemotron 3 Ultra | B | 77/96 | 80.2% | 9,022 | 8,985 | 49,499 | $0.48 |
| Alexein, GPT-4o | B | 78/96 | **81.2%** | 16,406 | 1,105 | 344,958 | $1.16 |
| NVIDIA agentic RAG, GPT-4o | B | 77/96 | 80.2% | 6,890 | 6,849 | 49,499 | $1.73 |

`results.json` has the same figures for every run, read from its files.

Every Alexein answer here came from search that checked each memory against the question (`fast: false`), which is
what Alexein's hosted MCP tool did on every search when these runs were made, on 11 December 2026 (see "How we
tested").

## What is here

```
runs/corpus-a/<run>/          our four runs on NVIDIA's corpus (186 questions)
runs/corpus-b/<run>/          our four runs on the second corpus (96 questions)
nvidia-published/corpus-a/    NVIDIA's two published runs, graded again with NVIDIA's grader
results.json                  every run's accuracy, tokens and cost in one file
scripts/check.py              recomputes every figure from the files, and can grade every answer again
```

Each run's folder holds three files:

- **`answers.jsonl`**: one line per question: its `id`, the `answer` the system gave, and the `source_ids` it cited.
- **`verdicts.jsonl`**: NVIDIA's grader's verdict on each answer, as the grader returns it: `correct`, the grading
  `mode`, the grader's `reason`, and evidence recall and precision for the cited documents.
- **`tokens.json`**: every token of the run, as NVIDIA's accounting proxy counted them, by phase and by model, with
  the run's cost and time. NVIDIA's published runs carry the counts from NVIDIA's own reports.

## Which tokens are counted

All of them. Every model call of both systems went through NVIDIA's accounting proxy, which counts each call before
it leaves, in two phases:

- **Ingestion** is everything a system spends to file the corpus. For Alexein, that is its internal ingestion model
  (the same model as the run's answering model) and the embeddings. For NVIDIA's agentic RAG, it is the embeddings.
- **Answering** is everything a system spends to answer the questions. For Alexein, that is the answering model,
  Alexein's internal model and the query embeddings. For NVIDIA's agentic RAG, it is the answering model (several
  calls a question, to plan and to answer) and the query embeddings.

Costs are in US dollars as billed by the provider, read from the usage of each reply. NVIDIA publishes tokens, not
dollars, for its own runs.

## How we tested

1. **NVIDIA's benchmark, unmodified.** NVIDIA's
   [`nemoclaw-community`](https://github.com/NVIDIA/nemoclaw-community) repository,
   [`examples/tools/agent-memory-benchmark`](https://github.com/NVIDIA/nemoclaw-community/tree/d21c68131a6eb4fc6f297791739e46e487735745/examples/tools/agent-memory-benchmark),
   at commit `d21c6813`. Its runner, its accounting proxy and its grader as published, with no file changed.
2. **Alexein as it ships.** The production engine, built from the exact commit production runs, served over its
   public HTTP API. Each corpus was written to it through the API, and each question was asked through Alexein's
   hosted MCP tool, `memory_search`, with a project key. The tool got the question text and nothing else. When
   these runs were made, that tool checked each memory against the question on every search, as the HTTP API's
   `"fast": false` does, and every answer here came from such a search. The MCP tool no longer checks, and has no
   setting for it, so a run through it now reads unchecked search. To ask for the checked search these runs used,
   call `POST /v2/memory/search` with `"fast": false`.
3. **NVIDIA's agentic RAG as it ships.** NVIDIA's own adapter with its own settings: 6 questions at a time, 3 rounds
   of 3 queries, the top 5 results each.
4. **The same models on both sides.** Two answering models, each run on both systems:
   `nvidia/nemotron-3-ultra-550b-a55b` with reasoning on while it answers, and `openai/gpt-4o`. Both systems used
   the same embedding model, `openai/text-embedding-3-small`.
5. **One endpoint, one counter.** Every model call of both systems went through NVIDIA's accounting proxy and then
   to the same provider endpoint.
6. **Grading.** NVIDIA's grader scored every answer of every system, unmodified. Paired tests are exact McNemar
   tests on the per-question outcomes.

On the second corpus, which is dated in 2027, Alexein's clock was set to the corpus's own present day. NVIDIA's
agentic RAG keeps no dates and ran as it ships.

## Check it yourself

```sh
python3 scripts/check.py
```

recomputes every run's accuracy and token totals from its files, and the paired tests. To grade every answer again
with NVIDIA's own grader, point it at NVIDIA's benchmark folder at commit `d21c6813`:

```sh
git clone https://github.com/NVIDIA/nemoclaw-community
git -C nemoclaw-community checkout d21c68131a6eb4fc6f297791739e46e487735745
python3 scripts/check.py --nvidia nemoclaw-community/examples/tools/agent-memory-benchmark
```

Standard library only, Python 3.10 or later.

## Alexein on its own models

On 7 December we ran the same benchmark with Alexein's own production models for ingestion and embedding, with the
same Nemotron 3 Ultra answering model and NVIDIA's grader: 178 of 186 (95.7%) on corpus A, and 75 of 96 (78.1%) on
corpus B. That run's answers and verdicts are in
[Alexein-AI/agent-memory-bench-alexein](https://github.com/Alexein-AI/agent-memory-bench-alexein).

## Licence

Our answers, verdicts, token counts and scripts are under the MIT licence (`LICENSE`). The answers in
`nvidia-published/` are NVIDIA's, from its benchmark repository, under the Apache License 2.0 (`NOTICE`).
