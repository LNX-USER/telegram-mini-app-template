import re
from unittest import mock

from django.core.cache import cache
from django.db import DatabaseError
from django.test import TestCase, override_settings
from django.urls import URLResolver, get_resolver
from rest_framework.test import APIClient

from users.models import CustomUser

OPEN = {
    "/api/health/",
    "/api/config/",
    "/api/tonconnect-manifest.json",
    "/admin/login/",
    "/admin/logout/",
}
# Only on a developer machine.
OPEN_PREFIXES = ("/api/dev/", "/api/schema/", "/api/docs/")


def all_paths(patterns, prefix="/"):
    for item in patterns:
        path = prefix + re.sub(r"<[^>]+>", "1", str(item.pattern))
        if isinstance(item, URLResolver):
            yield from all_paths(item.url_patterns, path)
        elif "(?P" not in path:
            yield path


class AccessTest(TestCase):
    def is_closed(self, path):
        for method in (self.client.get, self.client.post):
            response = method(path)
            to_login = response.headers.get("Location", "").startswith("/admin/login/")
            if response.status_code not in (401, 403) and not to_login:
                return False
        return True

    def test_strangers_see_only_the_open_endpoints(self):
        paths = set(all_paths(get_resolver().url_patterns))
        self.assertGreater(len(paths), 20)
        found = {path for path in paths if not self.is_closed(path)}
        self.assertEqual({path for path in found if not path.startswith(OPEN_PREFIXES)}, OPEN)


class ErrorsTest(TestCase):
    """The app shows a text by `code`, so an error without it is a bug."""

    def setUp(self):
        cache.clear()
        self.api = APIClient(raise_request_exception=False)
        self.api.force_authenticate(CustomUser.objects.create_user(1))

    def error(self, response):
        return response.status_code, response.json()["code"]

    def test_every_error_has_a_code(self):
        self.assertEqual(self.error(self.client.get("/api/me/")), (401, "not_authenticated"))
        self.assertEqual(self.error(self.api.get("/api/orders/none/")), (404, "not_found"))
        self.assertEqual(self.error(self.api.get("/api/no-such-page/")), (404, "not_found"))
        self.assertEqual(self.error(self.api.delete("/api/me/")), (405, "method_not_allowed"))
        broken = self.api.post("/api/orders/", "{", content_type="application/json")
        self.assertEqual(self.error(broken), (400, "parse_error"))

    def test_a_form_error_names_the_fields(self):
        response = self.api.post("/api/orders/", {"method": "cash"}, format="json")
        self.assertEqual(self.error(response), (400, "invalid"))
        self.assertEqual(set(response.json()["fields"]), {"product", "method"})

    def test_a_zero_byte_is_a_form_error(self):
        order = {"product": "a\0", "method": "stars"}
        response = self.api.post("/api/orders/", order, format="json")
        self.assertEqual(self.error(response), (400, "invalid"))

    def test_a_crash_is_json_too(self):
        with (
            mock.patch("config.views.connection.cursor", side_effect=DatabaseError),
            self.assertLogs("django.request", "ERROR"),
        ):
            self.assertEqual(self.error(self.api.get("/api/health/")), (500, "server_error"))


class ConfigTest(TestCase):
    def test_tells_the_app_where_it_runs(self):
        self.assertEqual(
            self.client.get("/api/config/").json(), {"emulator": True, "bot_username": "your_bot"}
        )

    @override_settings(EMULATOR=False)
    def test_hides_the_emulator_and_names_the_bot(self):
        with mock.patch("config.views.bot_username", return_value="shop_bot"):
            config = self.client.get("/api/config/").json()
        self.assertEqual(config, {"emulator": False, "bot_username": "shop_bot"})
