# Waferline: roadmap

**Waferline** is a hybrid knowledge graph + vector RAG system over the SEC filings of
the semiconductor supply chain. It answers multi-hop questions such as *"Which of NVIDIA's foundry
suppliers have fabs in a country that NVIDIA lists as a geopolitical risk?"*

**Groundtruth** will be Waferline's measurement layer: a golden set, retrieval metrics, config
comparisons, and a CI gate. **It's deferred until Waferline ships.** Until then, the repo keeps only
the eval pieces Project 1's own spec requires: a labeled question set (Phase 1) and recall@k (Phase 2).

Source specs: BASWE *Build These Six Projects* (Project 1) + *Six projects that prove you can do
the job* (Project 04, Groundtruth).

Stack: Python 3.12 · uv · Neo4j · Postgres + pgvector · Claude API · FastAPI · pytest

---

## The rule you're holding yourself to

> A project only counts when it has an eval, a number, and a tradeoff you can defend out loud.

The finished README opens with this table and nothing else above it:

| Hop count | Vector-only | Waferline | Δ |
|---|---|---|---|
| single hop | | | |
| two hop | | | |
| three hop | | | |
| aggregation | | | |
| out of scope (correct refusal) | | | |
| p95 latency / cost per query | | | |

---

## Schedule: 1.5-hour sessions

You work in **1.5-hour sessions**, so phases are measured in sessions, not days. The total is about
32 sessions (≈48 hours). That matches the guide's own estimate of 3–4 weeks at 10–12 hours a week,
so at one session a day expect roughly **5 weeks**. Phase 1 is the biggest; the guide warns it
always runs long.

| Phase | Sessions | Waferline | Eval work kept now | Done when |
|---|---|---|---|---|
| **1** | ~12 | Corpus, ontology, chunking, Claude extraction, entity resolution, `MERGE` into Neo4j | **Question set**: write questions *while you read*, each with its evidence quote (aim for 50; 20 is the floor) | Graph is queryable in Neo4j Browser, re-running ingest changes nothing, `golden_set.jsonl` has ≥20 rows |
| **2** | ~5 | Embed the same chunks into pgvector (HNSW), using shared chunk ids. Tune `ef_search` | **recall@k** on the question set, as the guide requires before building the router | recall@k reported for the chosen setup |
| **3** | ~5 | Router (small model → enum + low-confidence fallback), Cypher **template library**, routing log | n/a | Router decisions logged |
| **4** | ~5 | Merge graph paths + passages into one context, citation per claim, reject citations to chunks you didn't retrieve. FastAPI endpoint | n/a | `POST /ask` returns an answer with validated citations |
| **5** | ~5 | Benchmark vs vector-only baseline: accuracy by hop count, latency, cost per query, one-time graph build cost. Grow the question set to 50–100 | n/a | README opens with the table; "What didn't work" section written |

### Groundtruth: deferred until Waferline ships

When you come back to it, it plugs into the finished system and reuses the question set and
recall@k from above:
- MRR and nDCG, reported per question category
- Three config comparisons (chunk size, hybrid vs dense, reranker on/off) + a written recommendation
- A CI gate that fails a PR when recall@10 drops by more than 1 point, demonstrated on a bad change
- Error analysis of the 5 queries that still fail (retrieval failure vs generation failure)

### How a 1.5-hour session runs

| Minutes | What you do |
|---|---|
| 0–15 | **Theory:** one reading from that session's slot in the phase brief. Notes in your own words. |
| 15–20 | **Decide:** write the step's decision in `decisions.md` before coding. |
| 20–75 | **Build:** the smallest version that runs, then the step's Check. |
| 75–90 | **Close:** commit, and write one line in `decisions.md` on where you stopped and what's next. |

That last line is how you pick up cleanly tomorrow without spending 20 minutes remembering where you were.

**Thin slice first.** Phase 1 runs on **3 filings** (NVIDIA, AMD, TSMC) all the way into Neo4j before
you add the other 7. Two of them name the third as their foundry, so even the small graph has real
two-hop paths. You'll have a working pipeline after ~10 sessions instead of a perfect downloader and
nothing else, and scaling to 10 filings is then a loop change.

Each phase brief has a **must-ship** and a **stretch** list. Ship the must-ship part and move on.

## Repo layout (grows as you go)

```
waferline/
  ingest/        # Phase 1: fetch, parse, chunk
  extract/       # Phase 1: ontology, Claude extraction, resolution
  graph/         # Phase 1: Neo4j writer · Phase 3: Cypher templates
  vector/        # Phase 2: embeddings + pgvector
  router/        # Phase 3
  answer/        # Phase 4: merge + citations
  api/           # Phase 4: FastAPI
groundtruth/
  golden_set.jsonl   # Phase 1: versioned dataset, reviewed by you
  metrics.py         # Phase 2: recall@k (MRR/nDCG later)
  compare.py         # deferred
  gate.py            # deferred
docs/
  design.md                   # architecture, invariants, why each technology
  learning-path.md            # theory + reading list for each phase
  phase-1.md ... phase-5.md   # phase briefs (line-by-line guide: see phase-1.md)
  decisions.md                # every tradeoff you made, one line each
data/                         # gitignored: raw filings, caches
```

## Where this usually goes wrong (from the guide)

1. An open-ended ontology → a graph nobody can query.
2. Skipping entity resolution → "TSMC" exists as four disconnected nodes.
3. Letting the model write raw Cypher → a security hole and results you can't reproduce.
4. A corpus without real relationships → the graph has no point. (Semiconductor supply chains
   avoid this: everyone is someone's supplier, customer, or competitor.)
5. Groundtruth's own trap: eyeballing five queries, feeling good, shipping.
