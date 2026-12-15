# Day 1: Graph extraction + the golden set

**Goal for today:** real filings go in. A Neo4j graph you can query comes out, and every edge
cites the chunk that justified it. While you read the filings, you also write Groundtruth's
50-question golden set.

**Must-ship (tonight):**
- [ ] Neo4j and Postgres running locally
- [ ] 8–11 filings downloaded and parsed into clean section text
- [ ] Ontology written down (≤10 entity types, 8–15 relationship types)
- [ ] Deterministic chunker with stable chunk ids
- [ ] Extraction over the corpus with schema validation, retries, a hash cache and a cost estimate
- [ ] Entity resolution that collapses "TSMC" / "Taiwan Semiconductor Manufacturing Company Limited" / "TSMC Ltd."
- [ ] Idempotent `MERGE` writes, where every relationship carries `chunk_id` + `confidence`
- [ ] `groundtruth/golden_set.jsonl` with 50 human-written questions

**Stretch:** embedding-based resolution instead of string similarity · per-relationship
precision spot-check (sample 20 edges, mark right/wrong) · a graph visual screenshot for the README

You write the code. Each task below gives you the *what*, the *why*, hints, and a **check** that
tells you it's done. If you get stuck, ask me about the concept before asking for code.

---

## 0. Environment (≈30 min)

Docker isn't installed on this Mac. Pick one:
- **OrbStack** (recommended, a light Docker runtime for macOS): `brew install orbstack`, open it once, then
  `docker compose up -d` using the `docker-compose.yml` in the repo root.
- No Docker: Neo4j Desktop + `brew install postgresql@17 pgvector`. (You only need Postgres on Day 2.)

Then create the Python project:
```bash
uv init --package --python 3.12 --name waferline .
uv add anthropic pydantic neo4j python-dotenv httpx beautifulsoup4 lxml rapidfuzz tiktoken
uv add --dev pytest ipython
```
(`tiktoken` is only a rough local chunk-size counter. Billing estimates use Claude's own
`count_tokens`.)

**Check:** open http://localhost:7474, log in, and confirm `RETURN 1` works.

## 1. Corpus (≈1 hr)

**Why semiconductors:** the guide says a corpus without relationships kills the project. Chip
filings are full of relationships: who fabs for whom, sole-source suppliers, customer
concentration, export controls, fab locations, competitors.

Suggested set (latest annual filing for each):

| Company | Form | Why it's in the graph |
|---|---|---|
| NVIDIA | 10-K | fabless, depends on TSMC, China export controls |
| AMD | 10-K | fabless, TSMC, competes with NVIDIA and Intel |
| Intel | 10-K | IDM + foundry, fabs in several countries |
| Qualcomm | 10-K | fabless, customer concentration (Apple) |
| Broadcom | 10-K | fabless, acquisitions |
| Micron | 10-K | memory, fabs across Asia and the US |
| Applied Materials | 10-K | equipment supplier to the foundries |
| Lam Research | 10-K | equipment supplier |
| ASML | 20-F | EUV monopoly, export controls |
| TSMC | 20-F | the hub node: almost everyone links here |

**Scope cut:** extract only **Item 1 (Business)** and **Item 1A (Risk Factors)**. For the 20-Fs,
use the equivalent sections (Item 4, Item 3.D). That's where most of the relationships are, and it
keeps the cost and your reading time sane.

Hints:
- EDGAR requires a `User-Agent` header with your name and email. Put it in `.env`, never in code.
- `https://data.sec.gov/submissions/CIK##########.json` (10-digit, zero-padded) lists filings.
  Find the latest 10-K/20-F, then fetch the primary document from the Archives path.
- Throttle to ≤10 requests/sec. Save raw HTML to `data/raw/` so you never re-download.
- Section splitting is the fiddly part. Regex on `Item 1A` headings works for most of them.
  Expect one or two filings to need special handling, and write down which ones.

**Check:** `data/parsed/{doc_id}.json` holds `{doc_id, company, form, fiscal_year, sections: {item_1: "...", item_1a: "..."}}`
for every filing. Spot-read one and make sure there's no leftover HTML or table garbage.

## 2. Golden set: start now and keep it going all day (≈2 hrs total, interleaved)

This is **Groundtruth's** core asset, and it has to come from *you reading the filings*. Don't
have a model generate it in one shot. The Groundtruth spec is explicit about that.

Every time you read something that could anchor a question, write a row in
`groundtruth/golden_set.jsonl` (the format is in the file header comment and in
`groundtruth/README.md`).

Target mix (50 total, matching Day 5's breakdown):

| Category | Count | Example shape |
|---|---|---|
| `single_hop` | 12 | "Who manufactures NVIDIA's GPUs?" |
| `two_hop` | 12 | "Which countries host fabs of NVIDIA's foundry supplier?" |
| `three_hop` | 10 | "Which equipment makers supply the foundry that fabs both AMD's and NVIDIA's chips?" |
| `aggregation` | 8 | "Which companies in the corpus name TSMC as a supplier?" |
| `out_of_scope` | 8 | "What was NVIDIA's 2031 revenue?" → the system must refuse |

**The key design decision: record the evidence as a verbatim *quote*, not a chunk id.** Day 2 compares
chunk sizes. If the gold labels were chunk ids, every re-chunk would invalidate the golden set.
With quotes, "is this chunk relevant?" becomes "does this chunk contain (most of) the
gold quote?", and that holds for any chunking. Multi-hop questions get one evidence quote per hop.

**Check:** `wc -l` shows 50, every category is filled, every row has ≥1 evidence quote that
appears verbatim in `data/parsed/` (write a 10-line script to verify this. It will catch typos).

## 3. Ontology (≈45 min, do this before any extraction code)

The guide's #1 failure mode is an open-ended ontology. Here's a **starting point to argue with**.
Edit it to fit what you actually saw while reading.

Entities (≤10): `Company`, `Product`, `Technology` (process nodes, EUV, HBM…), `Facility` (fabs,
sites), `Country`, `Segment` (business segment), `Regulation` (export controls, CHIPS Act…), `Person`

Relationships (8–15): `SUPPLIES` (Company→Company), `MANUFACTURES_FOR` (foundry→customer),
`COMPETES_WITH`, `CUSTOMER_OF`, `PRODUCES` (Company→Product), `USES_TECHNOLOGY`,
`OPERATES` (Company→Facility), `LOCATED_IN` (Facility/Company→Country), `HAS_SEGMENT`,
`SUBJECT_TO` (Company→Regulation), `ACQUIRED`, `LED_BY`

Questions to settle and write in `docs/decisions.md`:
- Do you keep both `SUPPLIES` and `CUSTOMER_OF`, or only one direction? (Hint: think about what your
  Cypher templates on Day 3 will have to match.)
- Is `MANUFACTURES_FOR` a separate type, or `SUPPLIES` with a property?
- Do your golden set questions all map to paths in this ontology? If a question needs a relation you
  don't have, either the ontology or the question is wrong.

Encode the ontology as Pydantic models with `Literal[...]` / `Enum` types. Then the schema
*is* the ontology, and an invented type fails validation.

## 4. Chunking with stable ids (≈45 min)

- Chunk **within sections** (never across Item 1 → 1A). Start at ~800 tokens with ~100 overlap.
  You'll measure alternatives on Day 2.
- **The chunk id is the most important key in the whole system.** Graph edges cite it, pgvector rows
  use it, and citations resolve against it. It must be deterministic: the same input always gives the
  same id. Two options: `{doc_id}:{section}:{index}`, or a content hash. Think about what happens to
  each when you change chunk size, and write down your choice in `decisions.md`.
- Store chunks in `data/chunks/{doc_id}.jsonl` with `chunk_id, doc_id, section, start_char, end_char, text`.
  The char offsets let you map a golden-set quote to chunks later.

**Check:** chunk twice and get identical ids (assert it in a pytest test).

## 5. Extraction with Claude (≈2 hrs)

Per chunk, ask Claude for `{entities: [...], relationships: [{source, source_type, target, target_type, type, confidence}]}`.
`chunk_id` comes from *your code*, never the model.

API surface (lookup knowledge, not the learning part):
```python
resp = client.messages.parse(model=MODEL, max_tokens=..., system=..., messages=[...],
                             output_format=YourExtractionModel)
resp.parsed_output        # validated Pydantic instance
resp.usage                # input_tokens / output_tokens → log these
client.messages.count_tokens(model=MODEL, system=..., messages=[...]).input_tokens
```

Things you must build:
1. **Model choice:** `claude-haiku-5-5` is the obvious fit for bulk extraction ($0.10 / $0.50 per
   M tokens in/out under 100K-token prompts). Run 5 chunks through Haiku *and* `claude-sonnet-5-5`,
   compare by hand, and record what you see in `decisions.md`. That comparison is an interview answer.
2. **Budget before you run:** `count_tokens` on ~10 chunks → average → × chunk count → estimated $.
   Print it and require a `--yes` flag above a threshold. (The guide: *"this is where people
   accidentally spend two hundred dollars in an afternoon."*)
3. **Cache by hash:** key = sha256(chunk text + prompt version + model). Hit → read from
   `data/cache/`. Re-runs are free, and bumping the prompt version invalidates the cache correctly.
4. **Validate + retry:** structured outputs guarantee the JSON shape, but not *semantic* validity.
   Add your own checks (is the relationship type allowed between these entity types? Is the target
   actually mentioned in the chunk text?). On failure, retry once with the error fed back. Then log and skip.
5. **Prompt:** put the ontology, with a one-line definition and an example for each type, in the system
   prompt, and keep it byte-stable so it can be prompt-cached. Tell the model to extract only what the
   chunk states, not what it knows.

**Check:** a run over the full corpus prints chunks / cache hits / failures / tokens / $.
Running it a second time costs $0.00.

## 6. Entity resolution (≈1.5 hrs, the part everyone skips)

Raw extraction gives you "TSMC", "Taiwan Semiconductor Manufacturing Company Limited",
"TSMC Ltd.", "our foundry partner TSMC". These must become **one node** with an alias list.

Layered approach:
1. **Normalize:** casefold, strip punctuation and legal suffixes (Inc, Corp, Corporation, Ltd,
   Limited, Co, N.V., Holdings…).
2. **Exact match** on the normalized form.
3. **Fuzzy match** within the same entity type (`rapidfuzz`) above a threshold. Don't guess the
   threshold. Hand-label ~30 pairs (same / different) from your actual extracted names, then
   pick the threshold that gets them right. Save the labeled pairs as a test fixture.
4. **Acronyms** ("TSMC") won't fuzzy-match their long form. A small hand-written seed alias map for
   the ~10 corpus companies is legitimate. Say so in the README.
5. Output: `canonical_id`, `canonical_name`, `aliases[]` per entity.

Stretch: replace step 3 with embedding similarity (you'll have an embedding model on Day 2).

**Check:** `MATCH (c:Company) RETURN c.name, c.aliases ORDER BY c.name` shows no obvious
duplicates among the top 30 companies.

## 7. Write to Neo4j with MERGE (≈1 hr)

- Create **uniqueness constraints** first (`canonical_id` per label). `MERGE` without them is
  slow, and it races.
- `MERGE` nodes on `canonical_id`. `MERGE` relationships on `(source, type, target, chunk_id)` so that
  the same fact cited by two chunks gives two edges, each with its own evidence. (Or one edge with a
  `chunk_ids` list. Pick one and note why in `decisions.md`.)
- Also write `(:Chunk {chunk_id, doc_id, section})` nodes and `(:Chunk)-[:MENTIONS]->(entity)`.
  This is the bridge between the graph and the vector index on Day 2.
- Always use parameterized queries (`$name`), never f-strings into Cypher. That's the same habit
  as the Day 3 template library.

**Check (idempotency):**
```cypher
MATCH (n) RETURN count(n);   MATCH ()-[r]->() RETURN count(r);
```
Run ingest again. Both numbers are unchanged.

**Check (it's actually a graph):** write one 2-hop Cypher query by hand that answers one of your
`two_hop` golden questions. If you can't, go back to step 3.

---

## End-of-day log (fill in `docs/decisions.md`)
- Corpus: N filings, N chunks, extraction $ and tokens, cache hit rate on the second run
- Node/edge counts by type
- Resolution threshold and how you picked it
- What broke, and what you'd do differently

Then tell me how it went, and we'll start the Day 2 brief (pgvector + Groundtruth scorers).
