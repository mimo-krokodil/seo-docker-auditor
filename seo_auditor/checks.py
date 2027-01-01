from dataclasses import dataclass, field
from datetime import datetime, timezone
import socket
import ssl
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .html_seo import SEOSignals, parse_seo_html

USER_AGENT = "seo-docker-auditor/1.0 (+https://github.com/mimo-krokodil/seo-docker-auditor)"


@dataclass
class CheckFinding:
    name: str
    status: str  # PASS | WARN | FAIL
    detail: str


@dataclass
class AuditReport:
    url: str
    final_url: str
    status_code: int
    ttfb_ms: float
    ssl_days_remaining: int | None
    robots_txt_ok: bool
    sitemap_xml_ok: bool
    signals: SEOSignals
    findings: list[CheckFinding] = field(default_factory=list)
    score: int = 100


def check_ssl_expiry_days(hostname: str, port: int = 443, timeout: float = 5.0) -> int | None:
    """Returns days remaining until SSL certificate expiration, or None if unavailable."""
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((hostname, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
        not_after = cert.get("notAfter") if cert else None
        if not not_after:
            return None
        expiry = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        delta = expiry - datetime.now(timezone.utc)
        return delta.days
    except Exception:
        return None


def probe_url_exists(url: str, timeout: float = 5.0) -> bool:
    req = Request(url, headers={"User-Agent": USER_AGENT}, method="GET")
    try:
        with urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 400
    except Exception:
        return False


def evaluate_signals(
    status_code: int,
    ttfb_ms: float,
    ssl_days: int | None,
    is_https: bool,
    robots_ok: bool,
    sitemap_ok: bool,
    signals: SEOSignals,
) -> tuple[list[CheckFinding], int]:
    """Scores technical SEO and infrastructure health out of 100."""
    findings: list[CheckFinding] = []
    score = 100

    # 1. HTTP status
    if 200 <= status_code < 300:
        findings.append(CheckFinding("HTTP Status", "PASS", f"HTTP {status_code}"))
    else:
        findings.append(CheckFinding("HTTP Status", "FAIL", f"Unexpected HTTP {status_code}"))
        score -= 30

    # 2. TTFB latency
    if ttfb_ms <= 600:
        findings.append(CheckFinding("Response Time (TTFB)", "PASS", f"{ttfb_ms:.0f} ms"))
    elif ttfb_ms <= 1500:
        findings.append(CheckFinding("Response Time (TTFB)", "WARN", f"{ttfb_ms:.0f} ms (> 600 ms)"))
        score -= 5
    else:
        findings.append(CheckFinding("Response Time (TTFB)", "FAIL", f"{ttfb_ms:.0f} ms (> 1500 ms)"))
        score -= 12

    # 3. SSL/TLS
    if not is_https:
        findings.append(CheckFinding("HTTPS / SSL", "FAIL", "Site is not using HTTPS"))
        score -= 20
    elif ssl_days is None:
        findings.append(CheckFinding("HTTPS / SSL", "WARN", "Could not verify SSL expiry"))
        score -= 5
    elif ssl_days < 14:
        findings.append(CheckFinding("HTTPS / SSL", "FAIL", f"Certificate expires in {ssl_days} days"))
        score -= 20
    else:
        findings.append(CheckFinding("HTTPS / SSL", "PASS", f"Valid ({ssl_days} days remaining)"))

    # 4. robots.txt & sitemap.xml
    if robots_ok:
        findings.append(CheckFinding("robots.txt", "PASS", "Accessible"))
    else:
        findings.append(CheckFinding("robots.txt", "WARN", "Not found or inaccessible"))
        score -= 5

    if sitemap_ok:
        findings.append(CheckFinding("sitemap.xml", "PASS", "Accessible"))
    else:
        findings.append(CheckFinding("sitemap.xml", "WARN", "Not found at /sitemap.xml"))
        score -= 5

    # 5. Title & Meta Description
    if 10 <= len(signals.title) <= 65:
        findings.append(CheckFinding("Title Tag", "PASS", f"{len(signals.title)} chars"))
    elif signals.title:
        findings.append(CheckFinding("Title Tag", "WARN", f"{len(signals.title)} chars (ideal 10-65)"))
        score -= 5
    else:
        findings.append(CheckFinding("Title Tag", "FAIL", "Missing <title>"))
        score -= 15

    if 50 <= len(signals.meta_description) <= 165:
        findings.append(CheckFinding("Meta Description", "PASS", f"{len(signals.meta_description)} chars"))
    elif signals.meta_description:
        findings.append(
            CheckFinding("Meta Description", "WARN", f"{len(signals.meta_description)} chars (ideal 50-165)")
        )
        score -= 5
    else:
        findings.append(CheckFinding("Meta Description", "WARN", "Missing meta description"))
        score -= 8

    # 6. H1 & Canonical
    if len(signals.h1_list) == 1:
        findings.append(CheckFinding("H1 Heading", "PASS", "Exactly 1 H1 found"))
    elif len(signals.h1_list) > 1:
        findings.append(CheckFinding("H1 Heading", "WARN", f"Multiple H1 tags ({len(signals.h1_list)})"))
        score -= 4
    else:
        findings.append(CheckFinding("H1 Heading", "FAIL", "Missing H1 heading"))
        score -= 10

    if signals.canonical:
        findings.append(CheckFinding("Canonical URL", "PASS", signals.canonical))
    else:
        findings.append(CheckFinding("Canonical URL", "WARN", "Missing rel=canonical"))
        score -= 5

    # 7. Image alt attributes
    if signals.total_images == 0 or signals.images_without_alt == 0:
        findings.append(CheckFinding("Image Alt Text", "PASS", f"{signals.total_images} images checked"))
    else:
        findings.append(
            CheckFinding(
                "Image Alt Text",
                "WARN",
                f"{signals.images_without_alt}/{signals.total_images} images missing alt",
            )
        )
        score -= 5

    return findings, max(0, score)


def run_audit(url: str, timeout: float = 8.0) -> AuditReport:
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    req = Request(url, headers={"User-Agent": USER_AGENT})
    start = time.perf_counter()
    status_code = 0
    final_url = url
    html = ""

    try:
        with urlopen(req, timeout=timeout) as resp:
            status_code = resp.status
            final_url = resp.geturl()
            raw = resp.read(1_000_000)
            html = raw.decode("utf-8", errors="replace")
    except HTTPError as err:
        status_code = err.code
        final_url = err.geturl() or url
    except URLError as err:
        raise RuntimeError(f"Failed to reach {url}: {err.reason}") from err

    ttfb_ms = (time.perf_counter() - start) * 1000.0
    parsed = urlparse(final_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    ssl_days = check_ssl_expiry_days(parsed.hostname or "", parsed.port or 443) if parsed.scheme == "https" else None
    robots_ok = probe_url_exists(f"{origin}/robots.txt")
    sitemap_ok = probe_url_exists(f"{origin}/sitemap.xml")
    signals = parse_seo_html(html)

    findings, score = evaluate_signals(
        status_code=status_code,
        ttfb_ms=ttfb_ms,
        ssl_days=ssl_days,
        is_https=parsed.scheme == "https",
        robots_ok=robots_ok,
        sitemap_ok=sitemap_ok,
        signals=signals,
    )

    return AuditReport(
        url=url,
        final_url=final_url,
        status_code=status_code,
        ttfb_ms=ttfb_ms,
        ssl_days_remaining=ssl_days,
        robots_txt_ok=robots_ok,
        sitemap_xml_ok=sitemap_ok,
        signals=signals,
        findings=findings,
        score=score,
    )
