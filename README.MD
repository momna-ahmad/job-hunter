## Career Profile Dashboard

The Streamlit app is the starting point for entering profile data manually:
projects, skills, education, and work experience. It stores these records in
the PostgreSQL database configured by `DATABASE_URL` (intended to be Neon).
The dashboard creates its profile tables on startup if they do not exist.

Run it with:

```powershell
streamlit run app.py
```

The current dashboard is single-user and does not require resume upload.

## Job requirement extraction

When new JSearch jobs are saved, the original description is retained in
`jobs.jd_text`. The fetcher also asks an LLM to extract structured requirements
and stores the validated JSON in `jobs.requirements`. This field is derived
data; the description remains the source document. Extraction failures are
logged, and the job is still saved with `requirements` unset.

The extractor uses Gemini by default. Create a Gemini API key in Google AI
Studio and configure these variables in `.env`:

```text
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-gemini-api-key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Gemini Flash is available on Google's free tier, subject to its current usage
limits. Transient network errors, HTTP 5xx responses, and rate-limit responses
(HTTP 429) are retried up to three times. The extractor honors `Retry-After`
and provider retry delays when provided; otherwise it uses exponential backoff.
Configure `LLM_MAX_RETRIES` and `LLM_MAX_RETRY_DELAY_SECONDS` to adjust the
retry count and maximum permitted server-requested wait. Failed extractions
remain unset and can be retried later with `reextract_job_requirements.py`.
Token-limit 429 responses are skipped immediately for that job (the original
description is still saved), and processing continues with the next job.

To switch to Ollama, change the provider and set a locally available model.
The same Pydantic output schema is used for either provider:

```text
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=llama3.1
```

For an existing Neon database, apply
[`migrations/001_add_job_requirements.sql`](./migrations/001_add_job_requirements.sql)
once before running the fetcher. For a new database, the `jobs` table in
`db.sql` includes the column.

Existing extracted data can be regenerated from the unchanged `jobs.jd_text`:

```powershell
python reextract_job_requirements.py
python reextract_job_requirements.py --all
```

The first command fills missing requirements; `--all` replaces all extracted
requirements. Use `--limit N` to process only a subset.
