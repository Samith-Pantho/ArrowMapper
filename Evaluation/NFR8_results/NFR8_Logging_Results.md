# NFR8: Structured JSON Logging — Results

**Result: 5/5 checks passed** — PASS

## Two structured JSON logging channels

![Two structured JSON logging channels](NFR8_Logging_Architecture.png)

## Evidence channel A — System logs (`docker_log_sample.txt`)

- Raw lines searched: 1000
- Structured JSON lines found in search window: 136
- Plain-text lines in search window (e.g. uvicorn access log): 864
- Malformed JSON lines in search window: 0
- JSON lines kept in the sample file: 30
- Sample lines missing a required field: 0

## Evidence channel B — Audit log (`audit_log_sample.json`)

- Rows returned: 10
- Rows missing a required field: 0

## Checks

| Check | Result | Evidence |
|-------|--------|----------|
| docker logs captured successfully | PASS | docker exit code 0; 1000 raw line(s) searched |
| backend emits structured JSON application logs | PASS | 136 JSON line(s) found in the last 1000 raw lines |
| structured log lines contain all required JSONFormatter fields | PASS | 0/30 sampled JSON line(s) missing a required field |
| audit log API returns rows | PASS | 10 row(s) returned |
| audit log rows contain all required fields | PASS | 0/10 row(s) missing a required field |
