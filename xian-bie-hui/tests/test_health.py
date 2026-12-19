import unittest
from app import create_app

class HealthTest(unittest.TestCase):
    def test_health(self):
        client = create_app().test_client()
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok", "stage": "bootstrap"})

if __name__ == "__main__":
    unittest.main()
