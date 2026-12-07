# rag-study-assistant — Build Plan

Basic RAG over EMSE 6020 first. Week 0 is for learning, because none of the stack is assumed known. At about 8–10 h/week, each week holds roughly 5–7 issues of 1–2 hours each.

Format read by `create_github_issues.py`:
- `## Milestone: <title>` begins a milestone; `due:` = days after START_DATE; `description:` = one line.
- `### <issue title>` begins an issue; `labels:` = comma-separated; everything after that line, up to the next `###` or `##`, is the issue body. Don't use `##` or `###` inside a body.

## Milestone: Week 0 — Foundations
due: 6
description: Learn the four building blocks with toy scripts before touching course files.

### Set up the repo skeleton
labels: infra
Create the public repo and the layout from the spec, so every later issue has a place to land.

- [ ] Create the public repo `rag-study-assistant`
- [ ] Python 3.12 project managed with `uv`
- [ ] Folders: `ingest/`, `retrieve/`, `answer/`, `eval/`, `app/`, `db/`, `data/`, `tests/`
- [ ] `.gitignore` includes `data/`, `.env`, `logs/`
- [ ] `ruff` for lint and format, `pytest` for tests
- [ ] `.env.example` listing the API keys the project reads

**Done when:** `uv run pytest` passes with one trivial test, and a file put in `data/` does not show in `git status`.

### Learn: Postgres + pgvector in Docker
labels: learning, infra
All chunks, vectors and keyword indexes will live in one Postgres database.

- [ ] Install Docker Desktop
- [ ] `docker-compose.yml` running the `pgvector/pgvector` image with a named volume
- [ ] Connect with `psql`; run `CREATE EXTENSION vector;`
- [ ] Make a table with a `vector(3)` column, insert 5 rows, find the nearest with `ORDER BY embedding <=> '[...]' LIMIT 3`
- [ ] Do the same from Python with `psycopg`

Read: the pgvector README (distance operators, HNSW index).

**Done when:** a Python script inserts vectors and returns the nearest ones.

### Learn: embeddings and similarity search
labels: learning, retrieval
Understand what retrieval actually does before building it.

- [ ] Pick one API embedding model (check current pricing; it should cost cents for a whole course)
- [ ] Embed ~20 sentences taken from one EMSE 6020 slide deck
- [ ] Compute cosine similarity by hand with numpy; rank the sentences for 3 test queries
- [ ] Note where it ranks well and where it fails (exact terms, acronyms, numbers)

**Done when:** the script ranks sensibly and `docs/notes/embeddings.md` has 5–10 lines on what you saw.

### Learn: calling Claude with grounded context
labels: learning, generation
The answer step is a prompt plus a few chunks; practice it by hand first.

- [ ] Create an Anthropic API key; set a monthly spending limit in the console
- [ ] With the Python SDK, send a question plus 3 pasted text snippets labeled `[doc, p. N]`
- [ ] Prompt: use only the snippets, cite after each claim, reply exactly "Not found in the course materials" otherwise
- [ ] Try one question the snippets answer and one they don't

**Done when:** the script gives a cited answer to the first and refuses the second.

## Milestone: Week 1 — Ingest EMSE 6020
due: 13
description: Every page of EMSE 6020 is parsed, chunked, embedded and stored with its metadata.

### Collect and inventory EMSE 6020 materials
labels: ingest
Citations and filters depend on knowing what each file is.

- [ ] Copy slides, readings, homework + solutions, syllabus and notes into `data/emse6020/`
- [ ] Write `data/emse6020/manifest.csv`: file, doc_type (slides/reading/homework/syllabus/notes), week, title
- [ ] List Excel templates and scanned PDFs separately: out of scope for v1

**Done when:** every file has a manifest row.

### Database schema
labels: infra, ingest
- [ ] `documents`: id, course, title, doc_type, week, path, file_hash
- [ ] `chunks`: id, document_id, page_or_slide, text, token_count, `tsv` (generated tsvector), `embedding vector(N)`
- [ ] HNSW index on `embedding`, GIN index on `tsv`
- [ ] Schema in `db/schema.sql`, applied by `cli init-db`

**Done when:** `init-db` builds all tables in a fresh container.

### PDF parser
labels: ingest
- [ ] PyMuPDF, page by page, returning `(page_number, text)`
- [ ] Flag pages with under ~50 characters (likely scanned or image-only)
- [ ] Tests on a small PDF you generate (never a course file in `tests/`)

**Done when:** tests pass and a real reading parses with correct page numbers.

### PPTX parser
labels: ingest
- [ ] python-pptx, slide by slide, including text boxes, tables and speaker notes
- [ ] Return `(slide_number, text)`
- [ ] If some decks exist only as PDFs, they go through the PDF parser instead
- [ ] Tests on a generated .pptx

**Done when:** a real deck parses with correct slide numbers.

### Text cleaning
labels: ingest
- [ ] Drop lines repeated on over half the pages of a document (headers, footers, template text)
- [ ] Drop bare page numbers
- [ ] Tests with a fake document that has a repeated header

**Done when:** spot-checked pages from 3 documents show no template junk.

### Chunker
labels: ingest
- [ ] Split on slide boundaries and headings first
- [ ] Then pieces of ~500 tokens with ~15% overlap (`tiktoken` as a token-count approximation)
- [ ] A short slide stays one chunk; a chunk keeps its page or slide number
- [ ] Chunk size and overlap are parameters: Week 4 tests 250, 500 and 1,000
- [ ] Tests for boundaries, overlap and metadata

**Done when:** tests pass.

### Embed and store
labels: ingest, retrieval
- [ ] Batch embedding calls; retry on rate limits
- [ ] Insert documents and chunks in one transaction per file
- [ ] Skip files whose hash is already stored

**Done when:** a second ingest run of the same folder makes no API calls.

### `ingest` CLI command and spot check
labels: ingest
- [ ] `uv run python -m app.cli ingest data/emse6020`
- [ ] Print counts: documents, pages, chunks, flagged pages
- [ ] Spot-check 10 random chunks against their source pages; note problems in this issue

**Done when:** every page is searchable and 10 spot-checked chunks look right.

## Milestone: Week 2 — Baseline answers
due: 20
description: Vector search plus cited answers from the command line.

### Vector search
labels: retrieval
- [ ] `search(query, k=5, course=None)` returns chunks with score and metadata
- [ ] Embed the query with the same model used for the chunks

**Done when:** 5 test queries return the pages you'd expect.

### Answer prompt with citations and refusals
labels: generation
- [ ] Prompt template in `answer/prompt.py`; each chunk labeled `[title, p. N]`
- [ ] Rules: only the given chunks, a citation after each claim, the exact refusal string otherwise
- [ ] Parse the reply into answer text plus a list of cited sources
- [ ] Flag any citation that wasn't among the given chunks

**Done when:** the prompt passes the Week 0 test plus 3 new questions.

### `ask` CLI command
labels: generation, ui
- [ ] `cli ask "question" --k 5 --course emse6020` prints the answer and its sources
- [ ] Log each query to `logs/queries.jsonl`: question, chunk ids, latency, tokens

**Done when:** you can ask a question in one line and see where the answer came from.

### Sanity check with 10 hand-written questions
labels: eval
- [ ] Mix fact lookups, concepts as taught, and 2 out-of-scope questions
- [ ] For each failure, note whether retrieval missed or the answer step went wrong

**Done when:** 10 hand-written questions get correct citations, or each failure is explained.

## Milestone: Week 3 — Test set and harness
due: 27
description: A 100-question test set and a harness that records baseline numbers.

### Test-set format and validator
labels: eval
- [ ] JSONL fields: id, question, course, type (homework/lecture/unanswerable), source_doc, source_pages, reference_answer
- [ ] EMSE 6020 questions live in `data/eval/` (git-ignored): they're drawn from the professor's materials
- [ ] Validator checks that every source document and page exists in the database

**Done when:** the validator passes on 5 sample rows.

### Write the 100 questions
labels: eval
- [ ] ~60 adapted from EMSE 6020 homework and exams
- [ ] ~25 written from lectures and the syllabus
- [ ] 15 the materials can't answer
- [ ] Every answerable row has its source page and a reference answer

**Done when:** the validator passes on all 100.

### Retrieval metrics
labels: eval
- [ ] Recall@5: a labeled source page is among the top 5 chunks
- [ ] MRR: mean of 1 / rank of the first correct chunk
- [ ] Unit tests with hand-made rankings

**Done when:** tests pass.

### LLM judge for faithfulness and correctness
labels: eval
- [ ] Faithfulness: every claim is backed by its cited chunk
- [ ] Correctness: the answer matches the reference answer
- [ ] Judge returns JSON with a score and a one-line reason; use a stronger model than the answerer

**Done when:** the judge runs on 5 answers and its reasons make sense.

### Refusal accuracy and latency
labels: eval
- [ ] Refusal accuracy on the 15 unanswerable questions (exact string check)
- [ ] False refusals on answerable questions, reported separately
- [ ] Median latency from question to full answer

**Done when:** all three are computed for a test run.

### `run_eval.py` and results files
labels: eval
- [ ] Runs one config over the test set; `--subset 20` for quick runs
- [ ] Writes `eval/results/<date>_<config>.json` and appends a row to `eval/results/summary.csv`
- [ ] Prints a one-screen summary table

**Done when:** one command produces every metric in the spec's Evaluation table.

### Validate the judge against 30 hand grades
labels: eval
- [ ] Grade 30 answers by hand before looking at the judge's scores
- [ ] Compute agreement; revise the judge prompt where it disagrees

**Done when:** agreement is recorded in this issue and you trust the judge enough to use it.

### Record the baseline
labels: eval
- [ ] Experiment 1 config: vector only, 500-token chunks, no reranker
- [ ] Run the full 100 questions; commit the results file

**Done when:** the baseline's numbers are recorded.

## Milestone: Week 4 — Retrieval experiments
due: 34
description: Run experiments 2–5 from the spec against the baseline.

### Experiment configs
labels: infra, eval
- [ ] One config file per experiment in `configs/`: chunk size, overlap, search mode, reranker on/off, embedding model, k
- [ ] Ingest and answer read the config
- [ ] Chunks from different chunk sizes or embedding models stored side by side (e.g., a `config_id` column)

**Done when:** switching experiments means changing one flag.

### Chunk size: 250 vs 500 vs 1,000 tokens
labels: eval
- [ ] Re-ingest at each size; run the eval for each

**Done when:** three rows in `summary.csv`.

### Keyword search and reciprocal rank fusion
labels: retrieval
Learn first: why keyword search catches exact terms, acronyms and numbers that embeddings miss; how RRF merges two ranked lists.

- [ ] Postgres full-text search (`websearch_to_tsquery`), top 20
- [ ] Merge with the vector top 20 using RRF (k = 60)
- [ ] Run hybrid vs vector only

**Done when:** both rows are in `summary.csv`.

### Cross-encoder reranker
labels: retrieval
Learn first: bi-encoders (embeddings) vs cross-encoders (rerankers), and why rerankers are slower but more precise.

- [ ] A local open-source cross-encoder via `sentence-transformers`
- [ ] Rerank the merged list, keep the top 5
- [ ] Measure the latency it adds; run reranker on vs off

**Done when:** both rows are in `summary.csv`, with latency.

### Embedding models compared
labels: eval
- [ ] Your API model vs one open-source model run locally
- [ ] Re-embed and run the eval for each

**Done when:** both rows are in `summary.csv`.

### Results table and default config
labels: eval, docs
- [ ] Table from baseline to best config, one line on why each change helped or didn't
- [ ] Set the best config as the default

**Done when:** the table is in a README draft.

## Milestone: Week 5 — Streamlit and daily use
due: 41
description: A simple chat UI, a second course, and a week of real use.

### Streamlit chat
labels: ui
- [ ] Chat box with history for the session
- [ ] Each answer followed by an expandable list of sources: document, page, snippet
- [ ] Course picker
- [ ] Calls the answer pipeline directly; add FastAPI only if something else needs an HTTP API

**Done when:** `uv run streamlit run app/ui.py` gives a working chat.

### Course and week filters
labels: retrieval, ui
- [ ] Metadata filters applied in both vector and keyword search
- [ ] Course and week dropdowns in the UI

**Done when:** a filtered question returns chunks only from that course and week.

### Re-index only changed files
labels: ingest
- [ ] Compare file hashes; re-ingest changed files, delete chunks of removed ones
- [ ] `ingest` is safe to run any time

**Done when:** editing one file re-embeds only that file.

### Add the first Spring 2027 course
labels: ingest
- [ ] Manifest and ingest
- [ ] Re-run the EMSE 6020 eval to check nothing got worse

**Done when:** both courses are searchable and the EMSE 6020 numbers hold.

### Use it daily for a week
labels: eval
- [ ] Use it for real coursework every day
- [ ] Log each bad answer in `data/eval/failures.md`
- [ ] Turn the 5 most telling failures into new test questions

**Done when:** you've used it daily for a week.

## Milestone: Week 6 — Ship
due: 48
description: Public demo, CI, README with results, demo video, resume bullet.

### Public demo course
labels: docs, eval
Course files can't go in the repo, so a public course makes the project runnable by anyone.

- [ ] Pick an MIT OpenCourseWare course and check its license terms
- [ ] Ingest it; write a 20–30 question public test set and commit it
- [ ] Run the eval on it

**Done when:** a stranger can clone, ingest the public course and reproduce the numbers.

### CI with GitHub Actions
labels: infra
- [ ] Lint and tests on every pull request
- [ ] Eval on 20 public questions using an API-key secret; fail if recall@5 drops by more than 5 points
- [ ] Cache models and dependencies to keep runs fast

**Done when:** a pull request shows lint, tests and eval checks.

### README
labels: docs
- [ ] What it is and who it's for, in two sentences
- [ ] Architecture diagram
- [ ] Results table, baseline to final
- [ ] Setup steps that work from a fresh clone
- [ ] Key decisions: no LangChain, hybrid search, reranker

**Done when:** a classmate can set it up from the README alone.

### Demo video
labels: docs
- [ ] 2-minute screen recording on the public course: ask, see citations, show a refusal, show the results table

**Done when:** the video or GIF is linked from the README.

### Resume bullet
labels: docs
- [ ] Fill in the real numbers in the spec's bullet: courses, pages, recall@5 before and after

**Done when:** the bullet is on your resume.
