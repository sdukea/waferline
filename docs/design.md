# Waferline: system design

This is the whole system on one page. Every daily brief adds one box to this picture. If you can
redraw this from memory and explain each arrow, you can carry an interview loop on this project.

## The problem, in one paragraph

Plain vector RAG embeds chunks of text and retrieves the ones most *similar* to the question.
That works when the answer sits inside one chunk. It fails when the answer requires **joining facts
that live in different documents**: *"Which equipment makers supply the foundry that manufactures
NVIDIA's GPUs?"* needs NVIDIA's 10-K (who's our foundry → TSMC) and then TSMC's 20-F or the
equipment makers' 10-Ks (who supplies TSMC). No single chunk is similar to the whole question, so
similarity search retrieves fragments and the model guesses the join. A knowledge graph stores the
joins explicitly, so a two-hop question becomes a two-hop traversal.

Waferline keeps **both** stores and routes each question to the right one.

## Architecture

```
                         INGEST (offline, Phase 1–2)
 ┌──────────┐   ┌────────┐   ┌─────────┐   ┌──────────────┐   ┌────────────┐   ┌─────────┐
 │  EDGAR   │──▶│ parse  │──▶│  chunk  │──▶│  extract     │──▶│  resolve   │──▶│  Neo4j  │
 │ 10-K/20-F│   │sections│   │chunk_id │   │ (Claude,     │   │ entities   │   │ (graph) │
 └──────────┘   └────────┘   └────┬────┘   │  schema)     │   └────────────┘   └────┬────┘
                                  │        └──────────────┘                         │
                                  │        ┌──────────────┐                         │
                                  └───────▶│ embed → pg-  │                         │
                                           │ vector (HNSW)│◀────── chunk_id ───────▶│
                                           └──────┬───────┘   (shared key)          │
                                                  │                                 │
                         QUERY (online, Phase 3–4)  │                                 │
 ┌──────────┐   ┌──────────────┐   vector path    │                                 │
 │ question │──▶│   router     │──────────────────┘                                 │
 └──────────┘   │ (small model │   graph path: resolve entities → Cypher TEMPLATE ──┘
                │  → enum)     │   low confidence: run both
                └──────┬───────┘
                       ▼
                ┌──────────────┐   ┌──────────────┐   ┌──────────────────────────────┐
                │ merge + dedup│──▶│  generate    │──▶│ validate: every citation is a│──▶ answer
                │ label sources│   │ (cite chunk) │   │ chunk_id we actually retrieved│
                └──────────────┘   └──────────────┘   └──────────────────────────────┘

                         EVAL (Phase 2, Phase 5)
   question set (human-written, evidence = verbatim quotes) → recall@k, accuracy by hop count
```

## The five invariants (the design in one list)

These are the rules that make the system work. Most bugs come from breaking one of them.

1. **`chunk_id` is the shared key.** Graph edges cite it, vector rows are keyed by it, and citations
   resolve to it. It lets you go from a graph path back to the source sentence, and from a retrieved
   passage into the graph neighbourhood around it. It must be deterministic.
2. **Every stage is idempotent.** Re-running download, parse, extraction or graph writes changes
   nothing and costs nothing. (Disk cache, hash cache, `MERGE`.)
3. **The model never writes to the database or emits raw Cypher.** It fills parameters into
   templates you wrote. The model's output is validated against a schema before it touches anything.
4. **Every fact carries provenance.** Every edge has `chunk_id` + `confidence`. Every answer claim
   has a citation, and every citation is checked against what was actually retrieved.
5. **Measure before building on top.** You don't build the router on retrieval you haven't measured.
   You don't claim an improvement without a number from the same question set.

## Why each technology

| Choice | What it does here | The alternative you rejected, and why |
|---|---|---|
| **Neo4j** | Stores entities and typed relationships; Cypher makes multi-hop traversal one query | Recursive SQL joins work but get unreadable past 2 hops; a graph DB makes the hop structure explicit |
| **Postgres + pgvector** | Vector search *next to* ordinary columns (doc id, section, date) for filtering | A dedicated vector DB (Pinecone, Qdrant) adds another service; at ~10k chunks pgvector is plenty |
| **HNSW index** | Approximate nearest-neighbour search, fast at high recall | IVFFlat needs training and re-tuning as data grows; exact search is fine at this scale but doesn't teach you the recall/speed knob |
| **Claude Haiku 5.5 for extraction** | Cheap, fast structured extraction over thousands of chunks | Bigger models extract better but cost 20× more; you'll verify the gap on 5 chunks rather than assume it |
| **Structured outputs + Pydantic** | The response must match the ontology schema or it's rejected | Parsing free text with regexes breaks on the first unusual answer |
| **Cypher templates** | Router picks a template; model fills parameters only | Text-to-Cypher is a security hole (the model can write `DELETE`) and gives different queries for the same question |
| **FastAPI** | One `POST /ask` endpoint, typed request/response | Flask works too; FastAPI gives you Pydantic validation and docs for free |

## What you're claiming at the end

> Built a hybrid knowledge graph + vector RAG system over N SEC filings; raised multi-hop question
> accuracy from X% to Y% against a vector-only baseline, at Z ms p95.

Every word of that has to be backed by something in the repo. That's what the five phases produce.
