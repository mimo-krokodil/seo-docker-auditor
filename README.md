# seo-docker-auditor

> **Zero-dependency Technical SEO & Infrastructure Auditor** built with Python 3.11, packaged in a non-root Docker container, and automated with GitHub Actions CI.

Combines **Technical SEO**, **WordPress detection**, and **infrastructure health checks** in a single fast CLI tool suitable for local audits and CI/CD quality gates.

## What It Checks

- **Infrastructure & Performance**
  - HTTP status code & final resolved URL
  - Time to First Byte (`TTFB` in ms)
  - HTTPS & SSL/TLS certificate expiration (days remaining)
- **Technical & On-Page SEO**
  - `/robots.txt` and `/sitemap.xml` availability
  - `<title>` and `<meta name="description">` length checks
  - `<h1>` heading count and `rel="canonical"` presence
  - Image `alt` attribute coverage
  - Automatic **WordPress** detection (`wp-content` / `meta generator`)
- **Output & CI/CD Integration**
  - Terminal text, **Markdown** (`--markdown`), and **JSON** (`--json`) reports
  - Quality gate flag `--fail-under <score>` (exits with code `1` if score is below threshold)

## Quick Start (Python)

```bash
python -m unittest discover -s tests -v
python -m seo_auditor.cli https://mimo-krokodil.github.io/mimo-krokodil-cyber/ --markdown
```

## Run with Docker

```bash
docker build -t seo-docker-auditor .
docker run --rm seo-docker-auditor https://example.com --fail-under 70
```

## Project Structure

```text
seo-docker-auditor/
├── seo_auditor/
│   ├── html_seo.py      # HTML parser for on-page & WordPress SEO signals
│   ├── checks.py        # HTTP, TTFB, SSL expiry, robots/sitemap & scoring
│   ├── formatters.py    # Text, Markdown, and JSON report formatters
│   └── cli.py           # CLI entrypoint with --fail-under CI gate
├── tests/
│   └── test_auditor.py  # Unit tests (unittest / pytest compatible)
├── Dockerfile           # Minimal non-root Python 3.11 container
└── .github/workflows/ci.yml
```
