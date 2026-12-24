from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from bot_manager.auditor import (
    AuditError,
    PageParser,
    _get_same_origin,
    _normalize_url,
    _origin,
    run_site_audit,
)
from bot_manager.models import BotJob, CrawledLink, JobLog, SiteConfig


class PageParserTests(TestCase):
    def test_extracts_seo_fields_and_links(self):
        parser = PageParser()
        parser.feed(
            "<html><head><title>Sample</title>"
            '<meta name="description" content="A summary"></head>'
            "<body><h1>One</h1><h1>Two</h1><a href='/about'>About</a></body></html>"
        )

        self.assertEqual(" ".join(parser.title), "Sample")
        self.assertEqual(parser.description, "A summary")
        self.assertEqual(parser.h1_count, 2)
        self.assertEqual(parser.links, ["/about"])


class UrlScopeTests(TestCase):
    def test_normalizes_only_same_origin_links(self):
        origin = _origin("https://example.com/")
        self.assertEqual(
            _normalize_url("/article#section", "https://example.com/", origin),
            "https://example.com/article",
        )
        self.assertIsNone(
            _normalize_url("https://example.com.attacker.test/", "https://example.com/", origin)
        )
        self.assertIsNone(
            _normalize_url("https://other.example.com/", "https://example.com/", origin)
        )

    def test_rejects_urls_with_embedded_credentials(self):
        with self.assertRaises(AuditError):
            _origin("https://user:password@example.com/")

    def test_rejects_cross_origin_redirects(self):
        class FakeResponse:
            status_code = 302
            headers = {"Location": "https://other.example/"}

            def __init__(self):
                self.closed = False

            def close(self):
                self.closed = True

        class FakeSession:
            def __init__(self):
                self.response = FakeResponse()

            def get(self, *args, **kwargs):
                return self.response

        session = FakeSession()
        with self.assertRaises(AuditError):
            _get_same_origin(
                session,
                "https://example.com/",
                _origin("https://example.com/"),
            )
        self.assertTrue(session.response.closed)


class AuditExecutionTests(TestCase):
    def setUp(self):
        self.site = SiteConfig.objects.create(
            name="Example",
            main_url="https://example.com/",
            articles_url="https://example.com/articles/",
        )
        self.job = BotJob.objects.create(site=self.site)

    def test_requires_explicit_site_authorization(self):
        with patch("bot_manager.auditor.requests.Session") as session_class:
            run_site_audit(self.job.id)

        self.job.refresh_from_db()
        self.assertEqual(self.job.status, "failed")
        self.assertFalse(session_class.called)
        self.assertTrue(
            JobLog.objects.filter(job=self.job, level="error").exists()
        )

    @patch("bot_manager.auditor.time.sleep")
    @patch("bot_manager.auditor._load_robots", return_value=None)
    @patch("bot_manager.auditor.MAX_PAGES", 1)
    def test_persists_results_for_audited_page(self, _sleep, _robots):
        self.site.audit_authorized = True
        self.site.save(update_fields=["audit_authorized"])

        class FakeResponse:
            status_code = 200
            headers = {"Content-Type": "text/html; charset=utf-8"}

            def iter_content(self, chunk_size):
                return iter(
                    [
                        b"<title>Example</title>"
                        b'<meta name="description" content="Summary">'
                        b"<h1>Welcome</h1>"
                    ]
                )

            def close(self):
                pass

        with patch("bot_manager.auditor.requests.Session") as session_class:
            session = session_class.return_value
            session.get.return_value = FakeResponse()
            run_site_audit(self.job.id)

        self.job.refresh_from_db()
        self.assertEqual(self.job.status, "completed")
        page = CrawledLink.objects.get(site=self.site, url="https://example.com/")
        self.assertEqual(page.status_code, 200)
        self.assertEqual(page.page_title, "Example")
        self.assertEqual(page.meta_description, "Summary")
        self.assertEqual(page.h1_count, 1)
        self.assertFalse(session.trust_env)


class DashboardAccessTests(TestCase):
    def setUp(self):
        self.site = SiteConfig.objects.create(
            name="Example",
            main_url="https://example.com/",
            articles_url="https://example.com/articles/",
        )

    def test_dashboard_requires_staff_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/login/", response.url)

    def test_dashboard_renders_authorized_audit_form(self):
        self.site.audit_authorized = True
        self.site.save(update_fields=["audit_authorized"])
        staff_user = get_user_model().objects.create_user(
            username="staff",
            password="test-password",
            is_staff=True,
        )
        self.client.force_login(staff_user)

        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, f'action="/audit/{self.site.id}/"')
        self.assertContains(response, "csrfmiddlewaretoken")

    def test_audit_endpoint_requires_post_and_explicit_authorization(self):
        staff_user = get_user_model().objects.create_user(
            username="staff",
            password="test-password",
            is_staff=True,
        )
        self.client.force_login(staff_user)

        response = self.client.get(reverse("start_audit", args=[self.site.id]))
        self.assertEqual(response.status_code, 405)

        response = self.client.post(reverse("start_audit", args=[self.site.id]))
        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(BotJob.objects.exists())
