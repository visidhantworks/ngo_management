import psycopg2
from flask import Blueprint, request, jsonify
from .db import get_db
from .utils import bad_request

donation_items_bp = Blueprint('donation_items', __name__)


# ---------- CREATE (add) an item to a specific donation ----------
@donation_items_bp.route('/<donation_id>/items', methods=['POST'])
def add_donation_item(donation_id):
    # --- 1) validate donation_id type ---
    try:
        donation_id = int(donation_id)
    except (ValueError, TypeError):
        return jsonify({"message": "Invalid ID type"}), 400

    data = request.get_json() or {}
    required = ['item_name', 'item_category', 'quantity', 'unit']

    if not all(k in data for k in required):
        return bad_request("item_name, item_category, quantity, unit are required")

    # --- 2) validate quantity ---
    try:
        quantity = int(data.get('quantity'))
        if quantity <= 0:
            return jsonify({"message": "quantity must be greater than 0"}), 400
    except (ValueError, TypeError):
        return jsonify({"message": "quantity must be a number"}), 400

    try:
        with get_db() as (conn, cur):
            cur.execute(
                '''
                INSERT INTO Donation_Items 
                (donation_id, item_name, item_category, quantity, unit)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING item_id;
                ''',
                (
                    donation_id,
                    data.get('item_name'),
                    data.get('item_category'),
                    quantity,
                    data.get('unit')
                )
            )
            new_item_id = cur.fetchone()[0]
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    return jsonify({
        "message": "Item added to donation successfully!",
        "item_id": new_item_id
    }), 201


# ---------- READ all items for a specific donation ----------
@donation_items_bp.route('/<donation_id>/items', methods=['GET'])
def get_items_for_donation(donation_id):
    # --- 1) validate donation_id type ---
    try:
        donation_id = int(donation_id)
    except (ValueError, TypeError):
        return jsonify({"message": "Invalid ID type"}), 400

    try:
        with get_db() as (conn, cur):
            cur.execute(
                '''
                SELECT item_id, item_name, item_category, quantity, unit
                FROM Donation_Items
                WHERE donation_id = %s;
                ''',
                (donation_id,)
            )
            rows = cur.fetchall()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    # --- 2) not found handling for valid id but no items ---
    if not rows:
        return jsonify({"message": "Not found"}), 404

    item_list = [
        {
            "item_id": row[0],
            "item_name": row[1],
            "item_category": row[2],
            "quantity": row[3],
            "unit": row[4],
        }
        for row in rows
    ]

    return jsonify(item_list), 200
