from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, override_settings
from django.urls import reverse

from health.models import HealthRecord

from .helpers import PASSWORD, PLAIN_STATIC, BaseTest, add_days


@PLAIN_STATIC
class AuthenticationTests(BaseTest):
    def test_every_page_needs_login(self):
        for name in ["dashboard", "input", "analysis", "advice", "reminders", "database", "chart_data"]:
            response = self.client.get(reverse(f"health:{name}"))
            self.assertEqual(response.status_code, 302, name)
            self.assertTrue(response["Location"].startswith(reverse("login")), name)

    def test_signup_logs_in_and_hashes_password(self):
        response = self.client.post(reverse("signup"), {"username": "carol", "password1": "Very-Strong-Pass-77",
                                                         "password2": "Very-Strong-Pass-77"})
        self.assertRedirects(response, reverse("health:input"))
        user = get_user_model().objects.get(username="carol")
        self.assertTrue(user.password.startswith("pbkdf2_sha256$"))
        self.assertNotIn("Very-Strong-Pass-77", user.password)

    def test_weak_password_is_refused(self):
        self.client.post(reverse("signup"), {"username": "dave", "password1": "12345678", "password2": "12345678"})
        self.assertFalse(get_user_model().objects.filter(username="dave").exists())

    def test_login_ignores_outside_next_url(self):
        response = self.client.post(reverse("login") + "?next=https://evil.example.com",
                                    {"username": "alice", "password": PASSWORD})
        self.assertNotIn("evil.example.com", response["Location"])

    def test_logout_needs_post(self):
        self.login()
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.client.post(reverse("logout"))
        self.assertEqual(self.client.get(reverse("health:dashboard")).status_code, 302)


@PLAIN_STATIC
@override_settings(LOGIN_MAX_FAILURES=3)
class RateLimitTests(BaseTest):
    def fail(self, client=None, url=None):
        return (client or self.client).post(url or reverse("login"), {"username": "alice", "password": "wrong"})

    def test_account_locks_after_failures_even_with_right_password(self):
        for _ in range(3):
            self.assertEqual(self.fail().status_code, 200)
        locked = self.client.post(reverse("login"), {"username": "alice", "password": PASSWORD})
        self.assertEqual(locked.status_code, 429)
        self.assertContains(locked, "Too many failed attempts", status_code=429)

    def test_successful_login_resets_the_counter(self):
        self.fail()
        self.fail()
        self.client.post(reverse("login"), {"username": "alice", "password": PASSWORD})
        self.client.post(reverse("logout"))
        self.fail()
        self.assertEqual(self.fail().status_code, 200)

    def test_admin_login_is_also_limited(self):
        url = reverse("admin:login")
        for _ in range(3):
            self.fail(url=url)
        self.assertEqual(self.fail(url=url).status_code, 429)

    def test_lock_expires(self):
        for _ in range(3):
            self.fail()
        cache.clear()  # same as waiting for the lock time to pass
        response = self.client.post(reverse("login"), {"username": "alice", "password": PASSWORD})
        self.assertEqual(response.status_code, 302)


@PLAIN_STATIC
class UserAccessTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.bob_record = add_days(self.bob, days=1)[0]
        add_days(self.alice, days=10)

    def test_cannot_delete_another_users_record(self):
        self.login(self.alice)
        response = self.client.post(reverse("health:delete_record", args=[self.bob_record.id]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(HealthRecord.objects.filter(pk=self.bob_record.pk).exists())

    def test_can_delete_own_record(self):
        self.login(self.bob)
        response = self.client.post(reverse("health:delete_record", args=[self.bob_record.id]), follow=True)
        self.assertContains(response, "deleted")
        self.assertFalse(HealthRecord.objects.filter(pk=self.bob_record.pk).exists())

    def test_delete_needs_post(self):
        self.login(self.bob)
        response = self.client.get(reverse("health:delete_record", args=[self.bob_record.id]))
        self.assertEqual(response.status_code, 405)

    def test_pages_show_only_own_data(self):
        self.login(self.bob)
        self.assertEqual(self.client.get(reverse("health:database")).context["page"].paginator.count, 1)
        data = self.client.get(reverse("health:chart_data")).json()
        self.assertEqual(len(data["labels"]), 1)

    def test_chart_api_ignores_unknown_metrics(self):
        self.login()
        data = self.client.get(reverse("health:chart_data"), {"metric": ["__class__", "Water"]}).json()
        self.assertEqual([s["name"] for s in data["series"]], ["Water"])
        only_bad = self.client.get(reverse("health:chart_data"), {"metric": "__class__"}).json()
        self.assertEqual(only_bad["series"], [])

    def test_normal_user_cannot_open_admin(self):
        self.login()
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)


@PLAIN_STATIC
class CsrfAndRedirectTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.csrf_client = Client(enforce_csrf_checks=True)
        self.csrf_client.force_login(self.alice)

    def test_forms_need_csrf_token(self):
        response = self.csrf_client.post(reverse("health:input"), {"action": "submit_entry"})
        self.assertEqual(response.status_code, 403)

    def test_theme_toggle_needs_post(self):
        self.login()
        self.assertEqual(self.client.get(reverse("health:toggle_theme")).status_code, 405)

    def test_theme_toggle_never_redirects_off_site(self):
        self.login()
        response = self.client.post(reverse("health:toggle_theme"), {"next": "https://evil.example.com/x"},
                                    HTTP_REFERER="https://evil.example.com")
        self.assertEqual(response["Location"], reverse("health:dashboard"))
        response = self.client.post(reverse("health:toggle_theme"), {"next": "/analysis/"})
        self.assertEqual(response["Location"], "/analysis/")


@PLAIN_STATIC
class HeaderTests(BaseTest):
    def test_security_headers(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response["Referrer-Policy"], "same-origin")
        csp = response["Content-Security-Policy"]
        self.assertIn("default-src 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertNotIn("unsafe-eval", csp)

    def test_no_inline_scripts_in_pages(self):
        """The CSP blocks inline scripts, so pages must not depend on them."""
        add_days(self.alice, days=10)
        self.login()
        for name in ["dashboard", "input", "analysis", "advice", "reminders", "database"]:
            html = self.client.get(reverse(f"health:{name}")).content.decode()
            for tag in html.split("<script")[1:]:
                head = tag.split(">")[0]
                self.assertTrue("src=" in head or 'type="application/json"' in head, f"inline script on {name}")
            self.assertNotIn("onsubmit=", html, name)
            self.assertNotIn('style="', html, name)

    def test_cdn_files_have_integrity_hashes(self):
        add_days(self.alice, days=10)
        self.login()
        html = self.client.get(reverse("health:dashboard")).content.decode()
        for line in html.split("cdn.jsdelivr.net")[1:]:
            self.assertIn("integrity=", line[:400])

    def test_no_cors_header(self):
        self.login()
        response = self.client.get(reverse("health:chart_data"), HTTP_ORIGIN="https://evil.example.com")
        self.assertNotIn("Access-Control-Allow-Origin", response)
