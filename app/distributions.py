import psycopg2
from flask import Blueprint, request, jsonify
from .db import get_db
from .utils import bad_request
from datetime import datetime

distributions_bp = Blueprint('distributions', __name__)


# ---------- CREATE Distribution ----------
@distributions_bp.route('', methods=['POST'])
def add_distribution():
    data = request.get_json() or {}
    required = ['beneficiary_id', 'item_name', 'quantity_distributed', 'distribution_date']

    # Missing fields check
    if not all(k in data for k in required):
        return bad_request("beneficiary_id, item_name, quantity_distributed, distribution_date are required")

    # ---------- VALIDATION ----------
    # beneficiary_id must be int
    try:
        beneficiary_id = int(data.get('beneficiary_id'))
    except ValueError:
        return jsonify({"message": "Invalid ID type for beneficiary_id"}), 400

    # quantity_distributed must be positive number
    try:
        quantity = int(data.get('quantity_distributed'))
        if quantity <= 0:
            return jsonify({"message": "quantity_distributed must be greater than 0"}), 400
    except ValueError:
        return jsonify({"message": "quantity_distributed must be a number"}), 400

    # Validate distribution_date (YYYY-MM-DD)
    try:
        distribution_date = datetime.strptime(data.get('distribution_date'), "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"message": "distribution_date must be in YYYY-MM-DD format"}), 400

    # ---------- DB INSERT ----------
    try:
        with get_db() as (conn, cur):
            cur.execute(
                '''
                INSERT INTO Distributions 
                (beneficiary_id, item_name, quantity_distributed, distribution_date)
                VALUES (%s, %s, %s, %s)
                RETURNING distribution_id;
                ''',
                (
                    beneficiary_id,
                    data.get('item_name'),
                    quantity,
                    distribution_date
                )
            )
            new_distribution_id = cur.fetchone()[0]

    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    return jsonify({
        "message": "Distribution recorded successfully!",
        "distribution_id": new_distribution_id
    }), 201



# ---------- READ Distributions for a Beneficiary ----------
@distributions_bp.route('/beneficiary/<beneficiary_id>', methods=['GET'])
def get_distributions_for_beneficiary(beneficiary_id):

    # Invalid ID type check
    try:
        beneficiary_id = int(beneficiary_id)
    except ValueError:
        return jsonify({"message": "Invalid ID type"}), 400

    try:
        with get_db() as (conn, cur):
            cur.execute(
                '''
                SELECT distribution_id, item_name, quantity_distributed, distribution_date
                FROM Distributions
                WHERE beneficiary_id = %s
                ORDER BY distribution_date DESC;
                ''',
                (beneficiary_id,)
            )
            rows = cur.fetchall()

    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    # If valid ID but no distribution rows
    if not rows:
        return jsonify({"message": "Not found"}), 404

    distribution_list = [
        {
            "distribution_id": r[0],
            "item_name": r[1],
            "quantity_distributed": r[2],
            "distribution_date": r[3].strftime('%Y-%m-%d') if r[3] else None
        }
        for r in rows
    ]

    return jsonify(distribution_list), 200
