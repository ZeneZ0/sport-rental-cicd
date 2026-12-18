
import math
import os
import sqlite3

from flask import Flask, request, jsonify
from database import get_connection, init_db

RESOURCES = {
    "categories2": ["name"],
    "equipment": ["name", "category_id", "price_per_day"],
    "clients": ["full_name", "phone"],
    "rentals": ["client_id", "equipment_id", "start_date", "end_date", "status"],
    "payments": ["rental_id", "amount", "status"]
}

PAYMENT_STATUSES = ("pending", "paid", "cancelled")
MAX_SQLITE_INTEGER = 2**63 - 1


def validate_payment(values, creating=False):
    """Return an error message or None. Normalize valid amounts to float."""
    if creating:
        for field in ("rental_id", "amount"):
            if field not in values:
                return f"Missing required field: {field}"

    if "rental_id" in values:
        rental_id = values["rental_id"]
        if type(rental_id) is not int or not 1 <= rental_id <= MAX_SQLITE_INTEGER:
            return "rental_id must be a positive SQLite integer"

    if "amount" in values:
        amount = values["amount"]
        if type(amount) not in (int, float):
            return "amount must be a finite non-negative number"
        try:
            amount = float(amount)
        except (OverflowError, ValueError):
            return "amount must be a finite non-negative number"
        if not math.isfinite(amount) or amount < 0:
            return "amount must be a finite non-negative number"
        values["amount"] = amount

    if "status" in values:
        status = values["status"]
        if not isinstance(status, str) or status not in PAYMENT_STATUSES:
            return "status must be pending, paid or cancelled"

    return None


def create_app(db_path=None):
    if db_path is None:
        db_path = os.environ.get("DB_PATH", "rental.db")

    app = Flask(__name__)
    init_db(db_path)

    @app.get("/")
    def index():
        return jsonify({
            "project": "Sport Rental API Lite v3",
            "resources": list(RESOURCES.keys()),
            "status": "running"
        })

    @app.get("/api/health")
    def health():
        connection = get_connection(db_path)
        try:
            connection.execute("SELECT 1")
            return jsonify({"status": "ok"})
        finally:
            connection.close()

    def register_crud(table, fields):
        def collection():
            connection = get_connection(db_path)
            try:
                if request.method == "GET":
                    rows = connection.execute(
                        f"SELECT * FROM {table}"
                    ).fetchall()
                    return jsonify([dict(row) for row in rows])

                data = request.get_json(silent=True)
                if not isinstance(data, dict):
                    return jsonify({"error": "JSON object required"}), 400

                values = {
                    field: data[field]
                    for field in fields
                    if field in data
                }
                if not values:
                    return jsonify({"error": "No valid fields"}), 400

                if table == "payments":
                    error = validate_payment(values, creating=True)
                    if error is not None:
                        return jsonify({"error": error}), 400

                columns = ", ".join(values.keys())
                placeholders = ", ".join(["?"] * len(values))
                cursor = connection.execute(
                    f"INSERT INTO {table} "
                    f"({columns}) VALUES ({placeholders})",
                    list(values.values())
                )
                row = connection.execute(
                    f"SELECT * FROM {table} WHERE id = ?",
                    (cursor.lastrowid,)
                ).fetchone()
                connection.commit()
                return jsonify(dict(row)), 201

            except sqlite3.IntegrityError:
                connection.rollback()
                return jsonify({"error": "Invalid data or relation"}), 400
            finally:
                connection.close()

        def item(item_id):
            connection = get_connection(db_path)
            try:
                row = connection.execute(
                    f"SELECT * FROM {table} WHERE id = ?",
                    (item_id,)
                ).fetchone()
                if row is None:
                    return jsonify({"error": "Record not found"}), 404

                if request.method == "GET":
                    return jsonify(dict(row))

                if request.method == "DELETE":
                    connection.execute(
                        f"DELETE FROM {table} WHERE id = ?",
                        (item_id,)
                    )
                    connection.commit()
                    return jsonify({"message": "Deleted successfully"})

                data = request.get_json(silent=True)
                if not isinstance(data, dict):
                    return jsonify({"error": "JSON object required"}), 400

                values = {
                    field: data[field]
                    for field in fields
                    if field in data
                }
                if not values:
                    return jsonify({"error": "No valid fields"}), 400

                if table == "payments":
                    error = validate_payment(values)
                    if error is not None:
                        return jsonify({"error": error}), 400

                assignments = ", ".join(
                    f"{field} = ?" for field in values
                )
                connection.execute(
                    f"UPDATE {table} SET {assignments} WHERE id = ?",
                    [*values.values(), item_id]
                )
                updated = connection.execute(
                    f"SELECT * FROM {table} WHERE id = ?",
                    (item_id,)
                ).fetchone()
                connection.commit()
                return jsonify(dict(updated))

            except sqlite3.IntegrityError:
                connection.rollback()
                return jsonify({"error": "Invalid data or relation"}), 400
            finally:
                connection.close()

        app.add_url_rule(
            f"/api/{table}",
            endpoint=f"{table}_collection",
            view_func=collection,
            methods=["GET", "POST"]
        )
        app.add_url_rule(
            f"/api/{table}/<int:item_id>",
            endpoint=f"{table}_item",
            view_func=item,
            methods=["GET", "PUT", "DELETE"]
        )

    for table, fields in RESOURCES.items():
        register_crud(table, fields)

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("APP_PORT", "5000"))
    )
