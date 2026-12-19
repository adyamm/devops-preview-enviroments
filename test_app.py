import unittest

from app import response


class TestApp(unittest.TestCase):
    def test_health(self):
        self.assertEqual(response("/health"), (200, {"status": "ok"}))

    def test_version(self):
        status, payload = response("/")
        self.assertEqual(status, 200)
        self.assertTrue(payload["version"])

    def test_unknown_route(self):
        self.assertEqual(response("/missing")[0], 404)
