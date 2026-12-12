
import os
import sys
import tempfile
import unittest

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
)

from app import create_app


class SportRentalApiTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.db_path = os.path.join(self.temp_dir.name, "test.db")
        app = create_app(self.db_path)
        app.config["TESTING"] = True
        self.client = app.test_client()

    def create_record(self, resource, data):
        response = self.client.post(f"/api/{resource}", json=data)
        self.assertEqual(response.status_code, 201)
        return response.get_json()["id"]

    def check_crud(self, resource, data, update):
        record_id = self.create_record(resource, data)
        url = f"/api/{resource}/{record_id}"

        response = self.client.get(f"/api/{resource}")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(any(
            row["id"] == record_id for row in response.get_json()
        ))

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        for key, value in data.items():
            self.assertEqual(response.get_json()[key], value)

        response = self.client.put(url, json=update)
        self.assertEqual(response.status_code, 200)
        for key, value in update.items():
            self.assertEqual(response.get_json()[key], value)

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        for key, value in update.items():
            self.assertEqual(response.get_json()[key], value)

        response = self.client.delete(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["message"], "Deleted successfully")

        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def create_equipment(self):
        category_id = self.create_record("categories2", {"name": "Winter sports"})
        return self.create_record("equipment", {
            "name": "Skis",
            "category_id": category_id,
            "price_per_day": 500
        })

    def create_client(self):
        return self.create_record("clients", {
            "full_name": "Ivan Ivanov",
            "phone": "123456789"
        })

    def create_rental(self):
        client_id = self.create_client()
        equipment_id = self.create_equipment()
        return self.create_record("rentals", {
            "client_id": client_id,
            "equipment_id": equipment_id,
            "start_date": "2026-12-01",
            "end_date": "2026-12-02",
            "status": "active"
        })

    def create_payment(self):
        return self.create_record("payments", {
            "rental_id": self.create_rental(),
            "amount": 500,
            "status": "pending"
        })

    def assert_bad_request(self, response, message):
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error"], message)

    def assert_payments_empty(self):
        response = self.client.get("/api/payments")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), [])

    def get_payment(self, payment_id):
        response = self.client.get(f"/api/payments/{payment_id}")
        self.assertEqual(response.status_code, 200)
        return response.get_json()

    # Original six tests
    def test_health(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")

    def test_category_crud(self):
        self.check_crud(
            "categories2", {"name": "Winter sports"}, {"name": "Summer sports"}
        )

    def test_equipment_crud(self):
        category_id = self.create_record("categories2", {"name": "Sport"})
        self.check_crud("equipment", {
            "name": "Bicycle", "category_id": category_id, "price_per_day": 500
        }, {"price_per_day": 700})

    def test_client_crud(self):
        self.check_crud("clients", {
            "full_name": "Ivan Ivanov", "phone": "123456789"
        }, {"full_name": "Ivan Petrov"})

    def test_rental_crud(self):
        client_id = self.create_client()
        equipment_id = self.create_equipment()
        self.check_crud("rentals", {
            "client_id": client_id,
            "equipment_id": equipment_id,
            "start_date": "2026-12-01",
            "end_date": "2026-12-02",
            "status": "active"
        }, {"status": "completed"})

    def test_payment_crud(self):
        rental_id = self.create_rental()
        self.check_crud("payments", {
            "rental_id": rental_id, "amount": 500, "status": "pending"
        }, {"status": "paid"})

    # Eight new payment validation tests
    def test_payment_default_status_and_zero_amount(self):
        payment_id = self.create_record("payments", {
            "rental_id": self.create_rental(), "amount": 0
        })
        payment = self.get_payment(payment_id)
        self.assertEqual(payment["status"], "pending")
        self.assertEqual(payment["amount"], 0)

    def test_payment_valid_update(self):
        payment_id = self.create_payment()
        response = self.client.put(f"/api/payments/{payment_id}", json={
            "amount": 125.5, "status": "cancelled"
        })
        self.assertEqual(response.status_code, 200)
        payment = self.get_payment(payment_id)
        self.assertEqual(payment["amount"], 125.5)
        self.assertEqual(payment["status"], "cancelled")

    def test_payment_invalid_amount_on_create(self):
        rental_id = self.create_rental()
        invalid_amounts = [
            -1, "500", True, None, [], {},
            float("nan"), float("inf"), 10**400
        ]
        for amount in invalid_amounts:
            with self.subTest(amount=amount):
                response = self.client.post("/api/payments", json={
                    "rental_id": rental_id, "amount": amount
                })
                self.assert_bad_request(
                    response, "amount must be a finite non-negative number"
                )
                self.assert_payments_empty()

    def test_payment_invalid_status_on_create(self):
        rental_id = self.create_rental()
        for status in ("unknown", "PAID", "", None, True, [], {}):
            with self.subTest(status=status):
                response = self.client.post("/api/payments", json={
                    "rental_id": rental_id, "amount": 500, "status": status
                })
                self.assert_bad_request(
                    response, "status must be pending, paid or cancelled"
                )
                self.assert_payments_empty()

    def test_payment_missing_required_fields(self):
        rental_id = self.create_rental()
        cases = [
            ({"amount": 500}, "rental_id"),
            ({"rental_id": rental_id}, "amount")
        ]
        for payload, field in cases:
            with self.subTest(field=field):
                response = self.client.post("/api/payments", json=payload)
                self.assert_bad_request(response, f"Missing required field: {field}")
                self.assert_payments_empty()

    def test_payment_invalid_rental_on_create(self):
        for rental_id in (0, -1, "1", True, 1.5, None, 2**63):
            with self.subTest(rental_id=rental_id):
                response = self.client.post("/api/payments", json={
                    "rental_id": rental_id, "amount": 500
                })
                self.assert_bad_request(
                    response, "rental_id must be a positive SQLite integer"
                )
                self.assert_payments_empty()

        response = self.client.post("/api/payments", json={
            "rental_id": 999999, "amount": 500
        })
        self.assert_bad_request(response, "Invalid data or relation")
        self.assert_payments_empty()

    def test_payment_invalid_update_preserves_record(self):
        payment_id = self.create_payment()
        original = self.get_payment(payment_id)
        cases = [
            ({"amount": -1, "status": "paid"},
             "amount must be a finite non-negative number"),
            ({"amount": "500"}, "amount must be a finite non-negative number"),
            ({"amount": 100, "status": "unknown"},
             "status must be pending, paid or cancelled")
        ]
        for payload, message in cases:
            with self.subTest(payload=payload):
                response = self.client.put(f"/api/payments/{payment_id}", json=payload)
                self.assert_bad_request(response, message)
                self.assertEqual(self.get_payment(payment_id), original)

    def test_payment_invalid_rental_on_update(self):
        payment_id = self.create_payment()
        original = self.get_payment(payment_id)
        cases = [
            ({"rental_id": True}, "rental_id must be a positive SQLite integer"),
            ({"rental_id": 999999, "amount": 100}, "Invalid data or relation")
        ]
        for payload, message in cases:
            with self.subTest(payload=payload):
                response = self.client.put(f"/api/payments/{payment_id}", json=payload)
                self.assert_bad_request(response, message)
                self.assertEqual(self.get_payment(payment_id), original)


if __name__ == "__main__":
    unittest.main()
