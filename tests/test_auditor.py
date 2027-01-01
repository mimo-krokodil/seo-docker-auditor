import json
import unittest

from seo_auditor.checks import AuditReport, evaluate_signals
from seo_auditor.formatters import format_json, format_markdown, format_text
from seo_auditor.html_seo import parse_seo_html


class TestHTMLSEOParser(unittest.TestCase):
    def test_parses_wordpress_and_seo_signals(self) -> None:
        html = """
        <!doctype html>
        <html>
          <head>
            <title>My WordPress Site - Fast &amp; Optimized</title>
            <meta name="description" content="A clean WordPress site with strong technical SEO and fast response times." />
            <meta name="generator" content="WordPress 6.7" />
            <meta property="og:title" content="My WordPress Site" />
            <link rel="canonical" href="https://example.com/" />
            <link rel="stylesheet" href="/wp-content/themes/starter/style.css" />
          </head>
          <body>
            <h1>Welcome to My Site</h1>
            <img src="/hero.jpg" alt="Hero banner" />
            <img src="/icon.png" />
          </body>
        </html>
        """
        signals = parse_seo_html(html)
        self.assertEqual(signals.title, "My WordPress Site - Fast & Optimized")
        self.assertTrue(signals.is_wordpress)
        self.assertEqual(signals.canonical, "https://example.com/")
        self.assertEqual(signals.h1_list, ["Welcome to My Site"])
        self.assertEqual(signals.total_images, 2)
        self.assertEqual(signals.images_without_alt, 1)
        self.assertEqual(signals.og_tags.get("og:title"), "My WordPress Site")


class TestEvaluationAndFormatters(unittest.TestCase):
    def test_perfect_score_and_formatters(self) -> None:
        signals = parse_seo_html(
            """
            <html><head>
              <title>Optimal Title Length Here</title>
              <meta name="description" content="This meta description is well within the optimal 50 to 165 character range." />
              <link rel="canonical" href="https://example.com/" />
            </head><body><h1>Main Heading</h1></body></html>
            """
        )
        findings, score = evaluate_signals(
            status_code=200,
            ttfb_ms=180.0,
            ssl_days=60,
            is_https=True,
            robots_ok=True,
            sitemap_ok=True,
            signals=signals,
        )
        self.assertEqual(score, 100)
        report = AuditReport(
            url="https://example.com",
            final_url="https://example.com/",
            status_code=200,
            ttfb_ms=180.0,
            ssl_days_remaining=60,
            robots_txt_ok=True,
            sitemap_xml_ok=True,
            signals=signals,
            findings=findings,
            score=score,
        )
        self.assertIn("Score: 100/100", format_text(report))
        self.assertIn("**Overall Score:** `100/100`", format_markdown(report))
        parsed_json = json.loads(format_json(report))
        self.assertEqual(parsed_json["score"], 100)

    def test_penalizes_missing_https_and_title(self) -> None:
        signals = parse_seo_html("<html><body><p>Empty</p></body></html>")
        _, score = evaluate_signals(
            status_code=500,
            ttfb_ms=2000.0,
            ssl_days=None,
            is_https=False,
            robots_ok=False,
            sitemap_ok=False,
            signals=signals,
        )
        self.assertLess(score, 30)


if __name__ == "__main__":
    unittest.main()
