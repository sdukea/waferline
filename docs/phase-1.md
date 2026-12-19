# Phase 1: Corpus → knowledge graph (+ the question set)

**Phase output:** real SEC filings go in, and a Neo4j graph you can query comes out. Every edge
cites the chunk that justified it. While reading the filings you also write the question set that
Phase 2 (recall@k) and Phase 5 (benchmark) run on.

**Before coding:** look at the architecture in [design.md](design.md). This phase builds the top row
of that diagram. Readings come from [learning-path.md](learning-path.md), one per session (table below).

## Session plan (1.5 h each, ~12 sessions)

**Line-by-line guide:** every session's readings (exact sections), the code to type, and a note on
every line tying it to its source live in the *Waferline build guide* artifact:
https://claude.ai/artifact/DrjRkZSaEexKyTYkkhcAxx (private to you). This table is the summary.

**Thin slice first:** sessions 1–10 run on **3 filings only: NVIDIA, AMD, TSMC.** NVIDIA and AMD both
name TSMC as their foundry, so even this small graph has real two-hop paths. Session 11 scales to
all 10 filings with `WAFERLINE_ALL=1`; no code changes.

| # | First 15 min: read | Then build | Done when |
|---|---|---|---|
| 1 | IBM RAG video; Lewis et al. abstract + §1 + Fig. 1; SEC submissions API | `config.py` + **1a** `latest_filing` | NVIDIA's latest 10-K prints correctly |
| 2 | SEC *Accessing EDGAR Data*: Fair access, Paths | **1b** `download` for the 3 filings | 3 raw files; a re-run makes 0 requests |
| 3 | BeautifulSoup `get_text`/`decompose`; Python Unicode guide: Comparing Strings | **1c** HTML → clean text | Clean text, no XBRL junk at the start |
| 4 | Python `re`: flags, `match` | **1d** section splitting (TSMC's 20-F needs its own patterns) | 3 parsed files, every section > 5k chars |
| 5 | GraphRAG §1 + §3.2 | **Step 2** questions: write ~10 + `check_quotes.py` | 10 questions, quotes verified by script |
| 6 | GraphAcademy first module; Pinecone fixed-size chunking | **Step 3** ontology + **Step 4** chunking | Every question maps to a path; chunk ids are stable |
| 7 | Structured outputs; stop reasons | **Step 5a** prompt, validator, API call; Haiku vs Sonnet on 5 chunks | Comparison noted in decisions.md |
| 8 | Prompt caching; token counting; Mocks Aren't Stubs | **Step 5b** cache, retry, budget gate, full run | 2nd run costs $0.00 |
| 9 | Record linkage: preprocessing, blocking; RapidFuzz | **Step 6** resolution + labeled-pair tests | One TSMC node with all its spellings |
| 10 | Cypher `MERGE`, `UNWIND`, constraints, parameters | **Step 7** Neo4j writes | Two runs give identical counts; a 2-hop query works |
| 11 | Contextual Retrieval | Scale to all 10 filings; grow questions to ≥20 | All 10 in the graph; every category covered |
| 12 | GraphRAG App. A.2; Lewis §6 | Buffer: fix what broke, spot-check 20 edges | Phase 1 *Explain it* answered out loud |

If a session runs over, the next one starts where it stopped. The table is a guide, not a deadline.
Spend the last 15 minutes of every session committing and writing one line on where you stopped.

**How each step is laid out**
- **Why this step exists:** the problem it solves in the system
- **Build:** small sub-steps you implement in order
- **Decision to defend:** the engineering choice, the options, the tradeoff. Write your choice and
  one line of reasoning in [decisions.md](decisions.md). That file becomes your interview prep.
- **Interview question:** what you'll be asked, and the points a strong answer covers
- **Check:** how you know the step is done

**Must-ship for the phase:** steps 0–7 on all 10 filings, plus at least 20 questions.
**Stretch:** embedding-based entity resolution · precision spot-check of 20 random edges · a graph screenshot for the README.

---

## Step 0: Environment

**Why this step exists:** reproducibility. Anyone (including CI on Phase 3, and you in a month) has to
be able to rebuild the exact same environment.

**Build**
1. `uv init` ✅, `uv add` ✅. Commit `pyproject.toml`, `uv.lock` and `.python-version`.
2. Put `SEC_USER_AGENT` in `.env` (gitignored), not in `.env.example` (committed).
3. Install a Docker runtime before step 7. OrbStack: `brew install orbstack`, open it once, then
   `docker compose up -d`. Not needed for steps 1–6.

**Decision to defend:** *Why a lockfile?* `pyproject.toml` says which versions are allowed;
`uv.lock` pins the exact versions that were installed. Without it, a fresh install next month can
pull a new library version and change behaviour with no change to your code.

**Check:** `uv run python -c "import httpx, bs4, pydantic"` runs without error.

---

## Step 1: Corpus (sessions 1–4)

**Why this step exists:** the graph can only contain relationships the documents state. The guide's
fourth failure mode is a corpus with no real relationships, which makes the graph pointless.

**Decision to defend: why this corpus?** Semiconductor annual filings are dense with typed,
cross-company relationships: who manufactures for whom, sole-source suppliers, customer concentration,
fab locations, export controls, competitors. The companies also cite *each other*, so facts in one
filing join facts in another. That cross-document joining is exactly what vector-only RAG is bad at.

| prefix | Company | CIK | Form |
|---|---|---|---|
| nvda | NVIDIA | 1045810 | 10-K |
| amd | AMD | 2488 | 10-K |
| intc | Intel | 50863 | 10-K |
| qcom | Qualcomm | 804328 | 10-K |
| avgo | Broadcom | 1730168 | 10-K |
| mu | Micron | 723125 | 10-K |
| amat | Applied Materials | 6951 | 10-K |
| lrcx | Lam Research | 707549 | 10-K |
| asml | ASML | 937966 | 20-F |
| tsm | TSMC | 1046179 | 20-F |

Verify each CIK by printing the `name` field from the API. Never trust a lookup table you didn't check.

**Decision to defend: why only Business and Risk Factors?** That's where most relationships are
stated in prose. Financial statements are tables (numbers, not relationships), and MD&A repeats a lot
of Business. Cutting scope keeps extraction cost and your reading time sane. Record it as a known
limitation: questions about financial figures are out of scope.

### 1a. Find the filing — `edgar.py: latest_filing(client, cik, form)`

1. Build one module-level `httpx.Client` with the `User-Agent` header. Raise a clear error if
   `SEC_USER_AGENT` is missing.
2. GET `https://data.sec.gov/submissions/CIK{cik:010d}.json`, then `raise_for_status()`.
3. `recent = data["filings"]["recent"]` holds **parallel arrays** (`form[]`, `accessionNumber[]`,
   `primaryDocument[]`, `filingDate[]`, `reportDate[]`), newest first. Index `i` across all of them is
   one filing. `zip` them.
4. Return the first row where `form == "10-K"` exactly (`10-K/A` is an amendment, not the report).
5. `fiscal_year` comes from `reportDate`: a 10-K filed in February 2026 covers fiscal 2025.
6. If nothing matches, raise an error.

**Decision to defend: fail loudly.** Returning `None` or an empty dict lets a bad value travel
three stages down the pipeline before something breaks, far from the cause. Raising at the source
puts the error next to the bug.

**Check:** NVIDIA prints a `10-K`, a report date in late January, and an accession like `0001045810-YY-NNNNNN`.

### 1b. Download — `edgar.py: download(client, company)`

1. URL: `https://www.sec.gov/Archives/edgar/data/{cik}/{accession without dashes}/{primaryDocument}`
   (CIK without zero-padding here).
2. **doc_id** = `{prefix}-{form lowercased, no dash}-{fiscal_year}`, e.g. `nvda-10k-2026`.
3. If `data/raw/{doc_id}.html` exists, skip. Otherwise fetch and save it.
4. Save `data/raw/{doc_id}.meta.json` with CIK, accession, URL and filing date (you'll cite the source URL later).
5. Sleep ~0.15 s between requests (the SEC limit is 10 per second).
6. Loop over the table above.

**Decision to defend: separate download from parsing, and cache raw files.** Downloading is slow,
rate-limited and needs the network. Parsing is fast, and you'll rewrite it a dozen times. With raw
files on disk, every parser change re-runs in seconds with zero network calls. This is the first
instance of invariant 2 in design.md: every stage is idempotent.

**Decision to defend: the doc_id format.** It's human-readable, unique per filing, and it's the
prefix of every chunk id you'll create. Changing it later breaks every reference downstream, so
decide once.

**Interview question:** *"How would you make this ingestion pipeline safe to re-run?"* Cover:
content on disk keyed by a stable id, skip-if-present, no side effects on re-run, and the same idea
repeated at every stage (hash cache for extraction, `MERGE` for the graph).

**Check:** 10 HTML files in `data/raw/`; a second run makes zero requests.

### 1c. HTML → clean text — `parse.py`

1. Parse with BeautifulSoup (`lxml` parser).
2. Remove the `ix:header` elements first: inline-XBRL filings hide a block of machine-readable tag
   data there, and it would become the first few thousand characters of your text.
3. `soup.get_text(separator="\n")`, so headings stay on their own lines (1d depends on it).
4. Normalize: `unicodedata.normalize("NFKC", text)`, map curly quotes to straight ones, collapse runs
   of spaces, and collapse 3+ newlines into 2.

**Decision to defend: normalize once, at the source.** Your question set's evidence quotes must
match this text exactly. If the text has a non-breaking space where your quote has a normal one, the
Phase 2 match fails silently and recall looks worse than it is. Normalizing once, here, means every
later stage sees the same characters. And copy quotes *from the parsed JSON*, never from the browser.

### 1d. Section splitting — `parse.py`

1. Define heading patterns per form: 10-K uses `Item 1` / `Item 1A` / `Item 1B` (or `1C`, `2`);
   20-F uses `Item 4` (Information on the Company) and `Item 3.D` (Risk Factors).
2. Match headings only at the start of a line (`re.M | re.I`).
3. **The trap:** the table of contents also contains every heading. Collect *all* candidate positions,
   and pick the start/end pair that gives the **longest** section.
4. Sanity check: raise if a section is under 5,000 characters.
5. Write `data/parsed/{doc_id}.json`:
   `{doc_id, company, form, fiscal_year, source_url, sections: {"business": ..., "risk_factors": ...}}`.
   The keys are the same for both forms.

**Decision to defend: the "longest pair" heuristic.** Taking the first match grabs the TOC entry.
Taking the last breaks when a later paragraph says "see Item 1A". The real section is thousands of
words long and the TOC slice is a line, so length separates them reliably, and the length check
catches the cases where it doesn't.

**Decision to defend: same section keys for both forms.** Downstream code (chunking, extraction)
shouldn't need to know if a filing was a 10-K or a 20-F. Hiding that difference at the parsing
boundary is ordinary interface design.

**Expect** one or two filings to need a special case. Write down which ones and why in
decisions.md. That's material for the README's "what didn't work" section.

**Check:** 10 parsed files, every section over 5k characters, no XBRL or HTML junk at the start. Add
`tests/test_parse.py` asserting the length check on one real file.

---

## Step 2: Question set (sessions 5 and 11)

**Why this step exists:** Phase 2 measures recall@k on it, and Phase 5's benchmark is built on it.
Without labeled questions, every claim about the system is an opinion.

**Build**
1. Start the moment the first filing parses. Read its `risk_factors` and `business` text.
2. Whenever a passage could anchor a question, add a row to `groundtruth/golden_set.jsonl` (format in
   `groundtruth/README.md`).
3. Cover every category. Target mix for 50; scale down proportionally if you stop at 20:

| Category | For 50 | Example shape |
|---|---|---|
| `single_hop` | 12 | "Who manufactures NVIDIA's GPUs?" |
| `two_hop` | 12 | "Which countries host fabs of NVIDIA's foundry supplier?" |
| `three_hop` | 10 | "Which equipment makers supply the foundry that makes both AMD's and NVIDIA's chips?" |
| `aggregation` | 8 | "Which companies in the corpus name TSMC as a supplier?" |
| `out_of_scope` | 8 | "What was NVIDIA's 2031 revenue?" (correct answer: refuse) |

4. Write a ~10-line script that checks every evidence quote appears verbatim in its parsed file.

**Decision to defend: evidence as verbatim quotes, not chunk ids.** Chunk ids change whenever the
chunking changes. If labels were chunk ids, every chunking experiment would invalidate the dataset.
With quotes, "is this chunk relevant?" becomes "does this chunk contain the quote?", which holds
for any chunking.

**Decision to defend: written by you, while reading.** A model-generated question set tends to
contain questions the model finds easy, and it shares the blind spots of the system you're testing.
Human-written questions from real reading are the credible version. Writing them during Phase 1 costs
almost nothing because you're reading the filings anyway.

**Interview question:** *"How did you build your eval set?"* Cover: human-written from the source
documents, stratified by difficulty, evidence stored as quotes so it survives re-chunking, includes
out-of-scope questions to test refusals, versioned in git.

**Check:** ≥20 rows, every category present, the quote-checking script passes.

---

## Step 3: Ontology (session 6, before any extraction code)

**Why this step exists:** the guide's first failure mode is an open-ended ontology. "Extract all
entities" gives you thousands of one-off types (`ChipProduct`, `GPU_Product`, `Product`) and a graph
nobody can write queries against.

**Build**
1. Start from this draft and change it to fit what you actually read:
   - **Entities (≤10):** `Company`, `Product`, `Technology`, `Facility`, `Country`, `Segment`, `Regulation`, `Person`
   - **Relationships (8–15):** `SUPPLIES`, `MANUFACTURES_FOR`, `COMPETES_WITH`, `CUSTOMER_OF`,
     `PRODUCES`, `USES_TECHNOLOGY`, `OPERATES`, `LOCATED_IN`, `HAS_SEGMENT`, `SUBJECT_TO`, `ACQUIRED`, `LED_BY`
2. For each relationship type, write which entity types it allows (e.g. `OPERATES`: Company → Facility).
3. Map every question in your set to a path in this ontology. If one doesn't map, either the ontology
   or the question is wrong. Fix one of them.
4. Encode it in `src/waferline/extract/ontology.py` as Pydantic models, using `Literal[...]` or `Enum`
   for the type names.

**Decisions to defend** (write each in decisions.md)
- **Both directions or one?** `SUPPLIES` and `CUSTOMER_OF` are the same fact read in opposite
  directions. Storing both doubles the edges and creates disagreements when only one side is extracted.
  Storing one means every query has to know which direction to traverse (Cypher can match either
  direction, so this is cheap). Most designs keep one canonical direction.
- **`MANUFACTURES_FOR` vs `SUPPLIES` with a property?** A separate type makes "who fabs for NVIDIA"
  a simple pattern match. A property keeps the type count small. Decide based on how often your
  questions ask about manufacturing specifically.
- **Why encode it as Pydantic types?** The schema *is* the ontology: an invented type fails
  validation instead of quietly entering the graph.

**Interview question:** *"How did you design your ontology?"* Cover: started from the questions,
capped the type count on purpose, made every question map to a path, enforced it in code.

**Check:** every question maps to a path; `ontology.py` imports cleanly.

---

## Step 4: Chunking with stable ids (session 6)

**Why this step exists:** extraction runs per chunk, embeddings are per chunk, and citations point at
chunks. Chunk boundaries and ids are the skeleton of the whole system.

**Build** — `src/waferline/ingest/chunk.py`
1. Chunk *within* sections; never let a chunk span Business and Risk Factors.
2. Start at ~800 tokens with ~100 tokens of overlap. Prefer to break at paragraph boundaries.
3. Record `start_char` and `end_char` for every chunk.
4. Write `data/chunks/{doc_id}.jsonl`: `chunk_id, doc_id, section, start_char, end_char, text`.

**Decisions to defend**
- **Chunk size.** Smaller chunks give precise retrieval but cut sentences away from their context
  ("the Company" — which company?). Larger ones keep context but dilute the embedding and cost more
  tokens per retrieved chunk. 800 is a common starting point; Phase 2 measures whether it's right.
- **Overlap.** A fact that straddles a boundary would otherwise be split in half and found by
  neither chunk. Overlap costs some duplicate storage and extraction tokens.
- **The chunk id scheme.** Option A: `{doc_id}:{section}:{index}`, readable, but every id after a
  change shifts when chunking changes. Option B: hash of the text, stable for unchanged text, but
  opaque to read. Pick one and write why. This is the shared key from invariant 1 in design.md.
- **Why char offsets?** They let you map a question's evidence quote to whichever chunks cover it,
  under any chunking.

**Interview question:** *"How did you choose your chunk size?"* The strong answer isn't a number: it's
"I started at a common default and measured recall@k at several sizes on my labeled set." (Phase 2.)

**Check:** a pytest test that chunks a file twice and asserts the ids are identical.

---

## Step 5: Extraction with Claude (sessions 7–8)

**Why this step exists:** turning prose into typed `(entity)-[relationship]->(entity)` triples is
how the graph gets built.

**Build** — `src/waferline/extract/llm.py`
1. **System prompt:** the ontology, with a one-line definition and one example for each type, plus
   the rule "extract only what this text states, not what you know". Keep it byte-for-byte identical
   between calls (that's what makes prompt caching work).
2. **Call** with structured outputs, so the response must match your Pydantic schema:
   ```python
   resp = client.messages.parse(model=MODEL, max_tokens=..., system=SYSTEM,
                                messages=[{"role": "user", "content": chunk_text}],
                                output_format=ChunkExtraction)
   resp.parsed_output   # a validated ChunkExtraction instance
   resp.usage           # input_tokens / output_tokens: log them
   ```
   The `chunk_id` is attached by *your* code after the call; the model never sees or produces it.
3. **Estimate cost before the full run:** `client.messages.count_tokens(...)` on ~10 chunks, average
   it, multiply by the chunk count, and price it. Require a `--yes` flag above a threshold.
4. **Cache:** key = sha256(chunk text + prompt version + model name). On a hit, read the result from
   `data/cache/` instead of calling the API.
5. **Semantic validation** on top of the schema: is this relationship type allowed between these
   entity types? Does the source/target name actually appear in the chunk text? On failure, retry once
   with the error message included; if it fails again, log it and skip.
6. **Model comparison:** run 5 chunks through `claude-haiku-5-5` and `claude-sonnet-5-5`; compare by hand.

**Decisions to defend**
- **Model choice.** Haiku 5.5 costs $0.10 / $0.50 per million input/output tokens; Sonnet 5.5 costs
  $2 / $10. Extraction runs on every chunk, so the multiplier dominates. Use the bigger model only if
  the 5-chunk comparison shows Haiku missing relationships you care about. Write down what you saw.
- **Structured outputs vs "please return JSON".** Prompted JSON usually parses, until it doesn't.
  Constrained output guarantees the shape. It doesn't guarantee the *content* is right, which is why
  step 5.5 exists.
- **Cache key includes prompt version and model.** Changing either changes the output, so it must
  invalidate the cache. Without them in the key you'd silently serve stale extractions.
- **Budget gate.** The guide: this is "where people accidentally spend two hundred dollars in an
  afternoon". Estimating first makes cost a decision rather than a surprise.
- **`chunk_id` from code, not the model.** Models make up or mangle ids. Provenance has to be
  attached by deterministic code.

**Interview question:** *"How do you know your extractions are correct?"* Cover: schema validation
for shape, semantic checks for type rules and grounding in the text, a model comparison on a sample,
and (stretch) a precision spot-check of 20 random edges.

**Check:** a full run prints chunks, cache hits, failures, tokens and $. A second run costs $0.00.

---

## Step 6: Entity resolution (session 9, the step everyone skips)

**Why this step exists:** raw extraction produces "TSMC", "Taiwan Semiconductor Manufacturing Company
Limited", "TSMC Ltd." and "our foundry partner TSMC". Without resolution these are four nodes, and
a two-hop query through TSMC finds a quarter of the paths.

**Build** — `src/waferline/extract/resolve.py`
1. **Normalize:** casefold, strip punctuation and legal suffixes (Inc, Corp, Corporation, Ltd,
   Limited, Co, N.V., Holdings…).
2. **Exact match** on the normalized form.
3. **Fuzzy match** within the same entity type using RapidFuzz, above a threshold.
4. **Seed alias map** for acronyms that string similarity can't catch ("TSMC", "ASML"). Hand-written
   for the ~10 corpus companies.
5. Output per entity: `canonical_id`, `canonical_name`, `aliases[]`.

**Decisions to defend**
- **The threshold is measured, not guessed.** Hand-label ~30 name pairs from your real extractions as
  same/different, then pick the threshold that sorts them correctly. Save the pairs as a test fixture.
  Too low merges distinct companies (Applied Materials vs Applied Micro); too high leaves duplicates.
- **Compare only within a type.** "Micron" the Company and a Product with a similar name must not merge.
- **A hand-written seed map is legitimate.** It's the standard way to handle acronyms; say so openly
  in the README instead of hiding it.
- **Why not embeddings yet?** You don't have an embedding model until Phase 2. String similarity plus a
  seed map is a reasonable baseline; embeddings are the stretch upgrade.

**Interview question:** *"What happens if you skip entity resolution?"* Cover: fragmented nodes,
multi-hop queries silently missing paths, aggregation queries undercounting, and why this is invisible
unless you look for it.

**Check:** listing Company nodes shows no obvious duplicates among the top 30.

---

## Step 7: Write to Neo4j (session 10)

**Why this step exists:** this is where the extracted, resolved facts become a graph you can traverse.

**Build** — `src/waferline/graph/write.py`
1. Start Neo4j (`docker compose up -d`) and connect with the official `neo4j` driver (`uv add neo4j`).
2. Create **uniqueness constraints** on `canonical_id` for each label, before any writes.
3. `MERGE` entity nodes on `canonical_id`; set `name` and `aliases`.
4. `MERGE` relationships on `(source, type, target, chunk_id)`, with `confidence` as a property.
5. Write `(:Chunk {chunk_id, doc_id, section})` nodes and `(:Chunk)-[:MENTIONS]->(entity)` edges.
6. Use parameterized queries (`$name`), never string formatting into Cypher.

**Decisions to defend**
- **`MERGE` instead of `CREATE`.** `MERGE` means "match, or create if missing", so running ingest
  twice gives the same graph. That's invariant 2.
- **Constraints first.** Without a uniqueness constraint, `MERGE` scans every node to check for a match
  (slow), and two concurrent writes can both decide the node is missing and create duplicates.
- **One edge per citing chunk, or one edge with a `chunk_ids` list?** Separate edges keep each piece
  of evidence with its own confidence and make "how many filings state this?" a simple count. A list
  keeps the graph smaller. Pick one and write why.
- **`Chunk` nodes in the graph.** They're the bridge to the vector index on Phase 2: from a retrieved
  passage you can jump to the entities it mentions, and from a graph path back to the source text.
- **Parameterized queries.** Same reason as SQL injection, and the same habit you'll need for Phase 3's
  Cypher templates.

**Interview question:** *"Why do your graph and your vector store share chunk ids?"* Cover: it's the
join key between two stores. It enables citations from graph facts, expansion from passages into the
graph, and one consistent provenance story.

**Checks**
- **Idempotency:** count nodes and relationships, run ingest again, and confirm both counts are unchanged.
- **It's really a graph:** write one two-hop Cypher query by hand that answers one of your `two_hop`
  questions. If you can't, go back to step 3.

---

## End of phase

Add to [decisions.md](decisions.md):
- Corpus: N filings, N chunks, extraction tokens and $, cache hit rate on the second run
- Node and edge counts by type
- The resolution threshold and how you picked it
- What broke, and what you'd do differently

Then check yourself against Phase 1's *Explain it* questions in [learning-path.md](learning-path.md).
