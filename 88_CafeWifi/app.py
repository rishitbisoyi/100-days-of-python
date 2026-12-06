from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = BASE_DIR.parent / "66_CafeAPI" / "instance" / "cafes.db"

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-cafe-secret-key")
app.config["DB_PATH"] = str(DEFAULT_DB_PATH)


def get_db() -> sqlite3.Connection:
    """Open a SQLite connection to cafes.db with Row factory enabled."""
    conn = sqlite3.connect(app.config["DB_PATH"])
    conn.row_factory = sqlite3.Row
    return conn


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a sqlite3.Row into a JSON-serializable dictionary."""
    return {
        "id": row["id"],
        "name": row["name"],
        "map_url": row["map_url"],
        "img_url": row["img_url"],
        "location": row["location"],
        "has_sockets": bool(row["has_sockets"]),
        "has_toilet": bool(row["has_toilet"]),
        "has_wifi": bool(row["has_wifi"]),
        "can_take_calls": bool(row["can_take_calls"]),
        "seats": row["seats"],
        "coffee_price": row["coffee_price"],
    }


def query_cafes(
    search: str = "",
    wifi: bool = False,
    sockets: bool = False,
    toilet: bool = False,
    calls: bool = False,
) -> list[dict[str, Any]]:
    """Query cafes with optional text search and amenity filters."""
    clauses: list[str] = []
    params: list[Any] = []

    if search.strip():
        clauses.append("(LOWER(name) LIKE ? OR LOWER(location) LIKE ?)")
        pattern = f"%{search.strip().lower()}%"
        params.extend([pattern, pattern])
    if wifi:
        clauses.append("has_wifi = 1")
    if sockets:
        clauses.append("has_sockets = 1")
    if toilet:
        clauses.append("has_toilet = 1")
    if calls:
        clauses.append("can_take_calls = 1")

    sql = "SELECT * FROM cafe"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY id DESC"

    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [row_to_dict(r) for r in rows]


@app.route("/")
def index():
    search = request.args.get("q", "")
    wifi = request.args.get("wifi") == "1"
    sockets = request.args.get("sockets") == "1"
    toilet = request.args.get("toilet") == "1"
    calls = request.args.get("calls") == "1"

    cafes = query_cafes(
        search=search,
        wifi=wifi,
        sockets=sockets,
        toilet=toilet,
        calls=calls,
    )
    return render_template(
        "index.html",
        cafes=cafes,
        search=search,
        wifi=wifi,
        sockets=sockets,
        toilet=toilet,
        calls=calls,
    )


@app.route("/add", methods=["GET", "POST"])
def add_cafe():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        location = request.form.get("location", "").strip()
        map_url = request.form.get("map_url", "").strip()
        img_url = request.form.get("img_url", "").strip()
        seats = request.form.get("seats", "").strip() or "Unknown"
        coffee_price = request.form.get("coffee_price", "").strip() or "N/A"

        if not name or not location or not map_url or not img_url:
            flash("Please fill in Name, Location, Map URL, and Image URL.", "error")
            return render_template("add.html")

        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO cafe (
                    name, map_url, img_url, location,
                    has_sockets, has_toilet, has_wifi, can_take_calls,
                    seats, coffee_price
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    map_url,
                    img_url,
                    location,
                    int(bool(request.form.get("has_sockets"))),
                    int(bool(request.form.get("has_toilet"))),
                    int(bool(request.form.get("has_wifi"))),
                    int(bool(request.form.get("can_take_calls"))),
                    seats,
                    coffee_price,
                ),
            )
            conn.commit()
        flash(f"Added '{name}'!", "success")
        return redirect(url_for("index"))

    return render_template("add.html")


@app.route("/delete/<int:cafe_id>", methods=["POST"])
def delete_cafe(cafe_id: int):
    with get_db() as conn:
        cur = conn.execute("DELETE FROM cafe WHERE id = ?", (cafe_id,))
        conn.commit()
    if cur.rowcount:
        flash("Cafe deleted.", "success")
    else:
        flash("Cafe not found.", "error")
    return redirect(url_for("index"))


# --- REST API Endpoints ---


@app.route("/api/cafes", methods=["GET"])
def api_get_cafes():
    search = request.args.get("q", "")
    wifi = request.args.get("wifi") in ("1", "true", "True")
    sockets = request.args.get("sockets") in ("1", "true", "True")
    toilet = request.args.get("toilet") in ("1", "true", "True")
    calls = request.args.get("calls") in ("1", "true", "True")
    cafes = query_cafes(search=search, wifi=wifi, sockets=sockets, toilet=toilet, calls=calls)
    return jsonify({"cafes": cafes, "count": len(cafes)})


@app.route("/api/cafes", methods=["POST"])
def api_add_cafe():
    data = request.get_json(silent=True) or {}
    required = ("name", "map_url", "img_url", "location")
    missing = [k for k in required if not str(data.get(k, "")).strip()]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400

    with get_db() as conn:
        cur = conn.execute(
            """
            INSERT INTO cafe (
                name, map_url, img_url, location,
                has_sockets, has_toilet, has_wifi, can_take_calls,
                seats, coffee_price
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                data["name"].strip(),
                data["map_url"].strip(),
                data["img_url"].strip(),
                data["location"].strip(),
                int(bool(data.get("has_sockets", False))),
                int(bool(data.get("has_toilet", False))),
                int(bool(data.get("has_wifi", False))),
                int(bool(data.get("can_take_calls", False))),
                str(data.get("seats", "Unknown")).strip(),
                str(data.get("coffee_price", "N/A")).strip(),
            ),
        )
        conn.commit()
        new_id = cur.lastrowid
        row = conn.execute("SELECT * FROM cafe WHERE id = ?", (new_id,)).fetchone()
    return jsonify({"cafe": row_to_dict(row)}), 201


@app.route("/api/cafes/<int:cafe_id>", methods=["DELETE"])
def api_delete_cafe(cafe_id: int):
    with get_db() as conn:
        cur = conn.execute("DELETE FROM cafe WHERE id = ?", (cafe_id,))
        conn.commit()
    if cur.rowcount == 0:
        return jsonify({"error": "Cafe not found"}), 404
    return jsonify({"deleted": cafe_id})


if __name__ == "__main__":
    app.run(debug=True, port=5000)
