# Waferline: roadmap

**Waferline** is a hybrid knowledge graph + vector RAG system over the SEC filings of
the semiconductor supply chain. It answers multi-hop questions such as *"Which of NVIDIA's foundry
suppliers have fabs in a country that NVIDIA lists as a geopolitical risk?"*

**Groundtruth** is Waferline's measurement layer: a golden set, retrieval metrics, config
comparisons, and a CI gate. Waferline's claims are only as good as Groundtruth's numbers.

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

## One day per phase

| Day | Waferline | Groundtruth | Done when |
|---|---|---|---|
| **1** | Corpus, ontology, chunking, Claude extraction, entity resolution, `MERGE` into Neo4j | **Golden set**: write the 50 questions *while you read* and record each one's evidence passage | Graph is queryable in Neo4j Browser, re-running ingest changes nothing, `golden_set.jsonl` has 50 rows |
| **2** | Embed the same chunks into pgvector (HNSW), using shared chunk ids | **Scorers**: recall@k, MRR, nDCG. **3 comparisons**: chunk size, hybrid vs dense, reranker on/off. Pick the vector config | Results table + a written recommendation stating the tradeoff |
| **3** | Router (small model → enum + low-confidence fallback), Cypher **template library**, routing log | **CI gate** wired: a PR fails if recall@10 drops > 1 pt. Demonstrate it failing on a deliberately bad change | Router decisions logged; the gate has blocked one bad change |
| **4** | Merge graph paths + passages into one context, citation per claim, reject citations to chunks you didn't retrieve. FastAPI endpoint | Gate stays green through every router/merge change | `POST /ask` returns an answer with validated citations |
| **5** | Benchmark vs vector-only baseline: accuracy by hop count, latency, cost per query, one-time graph build cost | **Error analysis** of the 5 queries that still fail, and why (retrieval failure vs generation failure) | README opens with the table; "What didn't work" section written |

The guide estimates 3–4 weeks part time for this project. One day per phase is aggressive, so
each phase brief has a **must-ship** and a **stretch** list. Ship the must-ship part and move on.

## Repo layout (grows as you go)

```
waferline/
  ingest/        # Day 1: fetch, parse, chunk
  extract/       # Day 1: ontology, Claude extraction, resolution
  graph/         # Day 1: Neo4j writer · Day 3: Cypher templates
  vector/        # Day 2: embeddings + pgvector
  router/        # Day 3
  answer/        # Day 4: merge + citations
  api/           # Day 4: FastAPI
groundtruth/
  golden_set.jsonl   # Day 1: versioned dataset, reviewed by you
  metrics.py         # Day 2
  compare.py         # Day 2
  gate.py            # Day 3
docs/
  phase-1.md ... phase-5.md   # daily briefs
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
