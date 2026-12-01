
import os
import sqlite3

from flask import Flask, request, jsonify
from database import get_connection, init_db


# Available resources and their database fields
RESOURCES = {
    "categories": ["name"],

    "equipment": [
        "name",
        "category_id",
        "price_per_day"
    ],

    "clients": [
        "full_name",
        "phone"
    ],

    "rentals": [
        "client_id",
        "equipment_id",
        "start_date",
        "end_date",
        "status"
    ],

    "payments": [
        "rental_id",
        "amount",
        "status"
    ]
}


# Application factory
def create_app(db_path=None):

    if db_path is None:
        db_path = os.environ.get("DB_PATH", "rental.db")

    app = Flask(__name__)

    # Initialize database
    init_db(db_path)

    # Main application page
    @app.get("/")
    def index():
        return jsonify({
            "project": "Sport Rental API",
            "resources": list(RESOURCES.keys()),
            "status": "running"
        })

    # Application and database health check
    @app.get("/api/health")
    def health():
        connection = get_connection(db_path)

        try:
            connection.execute("SELECT 1")

            return jsonify({
                "status": "ok"
            })

        finally:
            connection.close()

    # Register CRUD operations for a resource
    def register_crud(table, fields):

        # GET collection / POST new record
        def collection():
            connection = get_connection(db_path)

            try:

                # READ: Get all records
                if request.method == "GET":

                    rows = connection.execute(
                        f"SELECT * FROM {table}"
                    ).fetchall()

                    return jsonify([
                        dict(row) for row in rows
                    ])

                # CREATE: Add a new record
                data = request.get_json(silent=True)

                if not isinstance(data, dict):
                    return jsonify({
                        "error": "JSON object required"
                    }), 400

                values = {
                    field: data[field]
                    for field in fields
                    if field in data
                }

                if not values:
                    return jsonify({
                        "error": "No valid fields"
                    }), 400

                columns = ", ".join(values.keys())

                placeholders = ", ".join(
                    ["?"] * len(values)
                )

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

                return jsonify({
                    "error": "Invalid data or relation"
                }), 400

            finally:
                connection.close()

        # GET / PUT / DELETE record by ID
        def item(item_id):
            connection = get_connection(db_path)

            try:

                row = connection.execute(
                    f"SELECT * FROM {table} WHERE id = ?",
                    (item_id,)
                ).fetchone()

                if row is None:
                    return jsonify({
                        "error": "Record not found"
                    }), 404

                # READ: Get a single record
                if request.method == "GET":

                    return jsonify(dict(row))

                # DELETE: Remove a record
                if request.method == "DELETE":

                    connection.execute(
                        f"DELETE FROM {table} WHERE id = ?",
                        (item_id,)
                    )

                    connection.commit()

                    return jsonify({
                        "message": "Deleted successfully"
                    })

                # UPDATE: Modify an existing record
                data = request.get_json(silent=True)

                if not isinstance(data, dict):
                    return jsonify({
                        "error": "JSON object required"
                    }), 400

                values = {
                    field: data[field]
                    for field in fields
                    if field in data
                }

                if not values:
                    return jsonify({
                        "error": "No valid fields"
                    }), 400

                assignments = ", ".join(
                    f"{field} = ?" for field in values
                )

                connection.execute(
                    f"UPDATE {table} SET {assignments} "
                    "WHERE id = ?",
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

                return jsonify({
                    "error": "Invalid data or relation"
                }), 400

            finally:
                connection.close()

        # Register collection routes
        app.add_url_rule(
            f"/api/{table}",
            endpoint=f"{table}_collection",
            view_func=collection,
            methods=["GET", "POST"]
        )

        # Register individual record routes
        app.add_url_rule(
            f"/api/{table}/<int:item_id>",
            endpoint=f"{table}_item",
            view_func=item,
            methods=["GET", "PUT", "DELETE"]
        )

    # Register CRUD for all resources
    for table, fields in RESOURCES.items():
        register_crud(table, fields)

    return app


# Run the application
if __name__ == "__main__":

    app = create_app()

    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("APP_PORT", "5000"))
    )
