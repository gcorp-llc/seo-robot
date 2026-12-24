from collections import deque
from html.parser import HTMLParser
import time
from urllib.parse import urldefrag, urljoin, urlsplit, urlunsplit
from urllib.robotparser import RobotFileParser

import requests
from django.utils import timezone

from bot_manager.models import BotJob, CrawledLink, JobLog


USER_AGENT = "SeoRobotAuditor/1.0"
MAX_PAGES = 25
MAX_PAGE_BYTES = 2 * 1024 * 1024
REQUEST_TIMEOUT = (5, 8)
REQUEST_DELAY_SECONDS = 1
MAX_REDIRECTS = 5


class AuditError(Exception):
    pass


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = []
        self.description = ""
        self.h1_count = 0
        self.links = []
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        attributes = {key.lower(): value or "" for key, value in attrs}
        tag = tag.lower()
        if tag == "title":
            self._in_title = True
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "meta" and attributes.get("name", "").lower() == "description":
            self.description = attributes.get("content", "").strip()
        elif tag == "a" and attributes.get("href"):
            self.links.append(attributes["href"])

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title.append(data.strip())


def _origin(url):
    parts = urlsplit(url)
    if (
        parts.scheme.lower() not in ("http", "https")
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
    ):
        raise AuditError("URL باید HTTP(S) و بدون اطلاعات ورود باشد.")
    try:
        port = parts.port
    except ValueError as exc:
        raise AuditError("پورت URL معتبر نیست.") from exc
    host = parts.hostname.lower().rstrip(".")
    default_port = 443 if parts.scheme.lower() == "https" else 80
    return parts.scheme.lower(), host, port or default_port


def _normalize_url(candidate, base_url, allowed_origin):
    try:
        absolute = urljoin(base_url, candidate.strip())
        absolute, _fragment = urldefrag(absolute)
        candidate_origin = _origin(absolute)
    except (AuditError, ValueError):
        return None
    if candidate_origin != allowed_origin:
        return None
    parts = urlsplit(absolute)
    host = parts.hostname.lower().rstrip(".")
    netloc = f"[{host}]" if ":" in host else host
    port = parts.port
    default_port = 443 if parts.scheme.lower() == "https" else 80
    if port and port != default_port:
        netloc = f"{netloc}:{port}"
    normalized = urlunsplit(
        (parts.scheme.lower(), netloc, parts.path or "/", parts.query, "")
    )
    return normalized if len(normalized) <= 500 else None


def _read_limited(response):
    content = bytearray()
    for chunk in response.iter_content(chunk_size=64 * 1024):
        if not chunk:
            continue
        content.extend(chunk)
        if len(content) > MAX_PAGE_BYTES:
            raise AuditError("اندازهٔ صفحه از سقف ۲ مگابایت بیشتر است.")
    return bytes(content)


def _get_same_origin(session, url, allowed_origin):
    current_url = url
    for _ in range(MAX_REDIRECTS + 1):
        response = session.get(
            current_url,
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
            allow_redirects=False,
            stream=True,
        )
        if response.status_code not in (301, 302, 303, 307, 308):
            return response, current_url
        location = response.headers.get("Location")
        response.close()
        if not location:
            raise AuditError("پاسخ تغییر مسیر فاقد مقصد است.")
        next_url = _normalize_url(location, current_url, allowed_origin)
        if not next_url:
            raise AuditError("تغییر مسیر به خارج از مبدأ مجاز رد شد.")
        current_url = next_url
    raise AuditError("تعداد تغییر مسیرها از حد مجاز بیشتر است.")


def _load_robots(session, start_url, allowed_origin):
    robots_url = urljoin(start_url, "/robots.txt")
    response, _final_url = _get_same_origin(session, robots_url, allowed_origin)
    try:
        if response.status_code in (404, 410):
            return None
        if response.status_code != 200:
            raise AuditError(
                f"دریافت robots.txt با وضعیت {response.status_code} ممکن نشد؛ "
                "برای رعایت سیاست سایت، ممیزی متوقف شد."
            )
        body = _read_limited(response).decode("utf-8", errors="replace")
    finally:
        response.close()
    parser = RobotFileParser()
    parser.parse(body.splitlines())
    return parser


def _record_log(job, message, level="info"):
    JobLog.objects.create(job=job, level=level, message=message)


def run_site_audit(job_id):
    job = BotJob.objects.select_related("site").get(pk=job_id)
    site = job.site
    job.status = "running"
    job.progress = 0
    job.current_step = "بررسی مجوز و تنظیمات سایت"
    job.save(update_fields=["status", "progress", "current_step"])
    session = None

    try:
        if not site.audit_authorized:
            raise AuditError("ابتدا در پنل مدیریت، مجوز ممیزی این سایت را تأیید کنید.")

        root_url = _normalize_url(site.main_url, site.main_url, _origin(site.main_url))
        allowed_origin = _origin(root_url)
        seeds = [root_url]
        if site.articles_url:
            article_url = _normalize_url(site.articles_url, root_url, allowed_origin)
            if not article_url:
                raise AuditError("نشانی بخش مقالات باید در همان مبدأ سایت باشد.")
            seeds.append(article_url)

        session = requests.Session()
        session.trust_env = False
        robots = _load_robots(session, root_url, allowed_origin)
        queue = deque(seeds)
        queued = set(seeds)
        audited = 0
        _record_log(
            job,
            f"ممیزی مجاز آغاز شد؛ سقف {MAX_PAGES} صفحه، بدون پروکسی و فقط در همان مبدأ.",
        )

        while queue and audited < MAX_PAGES:
            url = queue.popleft()
            if robots and not robots.can_fetch(USER_AGENT, url):
                _record_log(job, f"طبق robots.txt رد شد: {url}", level="warning")
                continue

            if audited:
                time.sleep(REQUEST_DELAY_SECONDS)
            response, final_url = _get_same_origin(session, url, allowed_origin)
            try:
                content_type = response.headers.get("Content-Type", "").lower()
                html = (
                    response.status_code < 400
                    and content_type.startswith("text/html")
                )
                body = _read_limited(response).decode("utf-8", errors="replace") if html else ""
                parser = PageParser()
                if body:
                    parser.feed(body)
                CrawledLink.objects.update_or_create(
                    site=site,
                    url=url[:500],
                    defaults={
                        "is_visited": True,
                        "status_code": response.status_code,
                        "page_title": " ".join(parser.title)[:500],
                        "meta_description": parser.description[:1000],
                        "h1_count": parser.h1_count,
                    },
                )
                audited += 1
                _record_log(job, f"بررسی شد ({response.status_code}): {url}")

                if html:
                    title = " ".join(parser.title).strip()
                    if not title:
                        _record_log(job, f"عنوان صفحه وجود ندارد: {url}", level="warning")
                    if not parser.description:
                        _record_log(
                            job, f"توضیحات متا وجود ندارد: {url}", level="warning"
                        )
                    if parser.h1_count == 0:
                        _record_log(job, f"تیتر H1 وجود ندارد: {url}", level="warning")
                    elif parser.h1_count > 1:
                        _record_log(
                            job,
                            f"بیش از یک تیتر H1 در صفحه یافت شد: {url}",
                            level="warning",
                        )
                    for href in parser.links:
                        link = _normalize_url(href, final_url, allowed_origin)
                        if link and link not in queued:
                            queued.add(link)
                            queue.append(link)
            finally:
                response.close()

            job.progress = min(95, int(audited * 95 / MAX_PAGES))
            job.current_step = f"بررسی {audited} صفحه"
            job.save(update_fields=["progress", "current_step"])

        if not audited:
            raise AuditError("هیچ صفحهٔ قابل بررسی یافت نشد؛ robots.txt و نشانی سایت را بررسی کنید.")
        job.status = "completed"
        job.progress = 100
        job.current_step = f"ممیزی {audited} صفحه تکمیل شد"
        _record_log(job, f"ممیزی تمام شد؛ {audited} صفحه بررسی شد.")
    except Exception as exc:
        job.status = "failed"
        job.current_step = "ممیزی ناموفق"
        _record_log(job, str(exc), level="error")
    finally:
        if session is not None:
            session.close()
        job.finished_at = timezone.now()
        job.save(
            update_fields=[
                "status",
                "progress",
                "current_step",
                "finished_at",
            ]
        )
