
import os
import sys
import tempfile
import unittest


# Add project root to Python import path
sys.path.insert(
    0,
    os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..")
    )
)

from app import create_app


class SportRentalApiTestCase(unittest.TestCase):

    # Prepare a separate database before each test
    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()

        self.addCleanup(self.temp_dir.cleanup)

        self.db_path = os.path.join(
            self.temp_dir.name,
            "test.db"
        )

        app = create_app(self.db_path)

        app.config["TESTING"] = True

        self.client = app.test_client()

    # Remove temporary database after each test
    def tearDown(self):

        self.temp_dir.cleanup()

    # Helper: create a record and return its ID
    def create_record(self, resource, data):

        response = self.client.post(
            f"/api/{resource}",
            json=data
        )

        self.assertEqual(
            response.status_code,
            201
        )

        return response.get_json()["id"]

    # Helper: check all CRUD operations
    def check_crud(self, resource, data, update):

        # CREATE: create a new record
        record_id = self.create_record(
            resource,
            data
        )

        url = f"/api/{resource}/{record_id}"

        # READ: get all records
        response = self.client.get(
            f"/api/{resource}"
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertTrue(
            any(
                row["id"] == record_id
                for row in response.get_json()
            )
        )

        # READ: get a single record
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            200
        )

        for key, value in data.items():

            self.assertEqual(
                response.get_json()[key],
                value
            )

        # UPDATE: modify the record
        response = self.client.put(
            url,
            json=update
        )

        self.assertEqual(
            response.status_code,
            200
        )

        for key, value in update.items():

            self.assertEqual(
                response.get_json()[key],
                value
            )

        # Check that changes were saved
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            200
        )

        for key, value in update.items():

            self.assertEqual(
                response.get_json()[key],
                value
            )

        # DELETE: remove the record
        response = self.client.delete(url)

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            response.get_json()["message"],
            "Deleted successfully"
        )

        # Check that the deleted record is not found
        response = self.client.get(url)

        self.assertEqual(
            response.status_code,
            404
        )

    # Helper: create equipment with a category
    def create_equipment(self):

        category_id = self.create_record(
            "categories",
            {
                "name": "Winter sports"
            }
        )

        return self.create_record(
            "equipment",
            {
                "name": "Skis",
                "category_id": category_id,
                "price_per_day": 500
            }
        )

    # Helper: create a client
    def create_client(self):

        return self.create_record(
            "clients",
            {
                "full_name": "Ivan Ivanov",
                "phone": "123456789"
            }
        )

    # Helper: create a rental
    def create_rental(self):

        client_id = self.create_client()

        equipment_id = self.create_equipment()

        return self.create_record(
            "rentals",
            {
                "client_id": client_id,
                "equipment_id": equipment_id,
                "start_date": "2026-12-01",
                "end_date": "2026-12-02",
                "status": "active"
            }
        )

    # TEST 1: application health check
    def test_health(self):

        response = self.client.get(
            "/api/health"
        )

        self.assertEqual(
            response.status_code,
            200
        )

        self.assertEqual(
            response.get_json()["status"],
            "ok"
        )

    # TEST 2: category CRUD operations
    def test_category_crud(self):

        self.check_crud(
            "categories",
            {
                "name": "Winter sports"
            },
            {
                "name": "Summer sports"
            }
        )

    # TEST 3: equipment CRUD operations
    def test_equipment_crud(self):

        category_id = self.create_record(
            "categories",
            {
                "name": "Sport"
            }
        )

        self.check_crud(
            "equipment",
            {
                "name": "Bicycle",
                "category_id": category_id,
                "price_per_day": 500
            },
            {
                "price_per_day": 700
            }
        )

    # TEST 4: client CRUD operations
    def test_client_crud(self):

        self.check_crud(
            "clients",
            {
                "full_name": "Ivan Ivanov",
                "phone": "123456789"
            },
            {
                "full_name": "Ivan Petrov"
            }
        )

    # TEST 5: rental CRUD operations
    def test_rental_crud(self):

        client_id = self.create_client()

        equipment_id = self.create_equipment()

        self.check_crud(
            "rentals",
            {
                "client_id": client_id,
                "equipment_id": equipment_id,
                "start_date": "2026-12-01",
                "end_date": "2026-12-02",
                "status": "active"
            },
            {
                "status": "completed"
            }
        )

    # TEST 6: payment CRUD operations
    def test_payment_crud(self):

        rental_id = self.create_rental()

        self.check_crud(
            "payments",
            {
                "rental_id": rental_id,
                "amount": 500,
                "status": "pending"
            },
            {
                "status": "paid"
            }
        )


if __name__ == "__main__":

    unittest.main()
