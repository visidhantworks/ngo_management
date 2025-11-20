import psycopg2
from flask import Blueprint, request, jsonify
from .db import get_db
campaigns_bp = Blueprint('campaigns', __name__)

@campaigns_bp.route('/<campaign_id>/donations', methods=['GET'])
def get_donations_for_campaign(campaign_id):

    # --- 1. INVALID TYPE CHECK ---
    try:
        campaign_id = int(campaign_id)
    except ValueError:
        return jsonify({"message": "Invalid ID type"}), 400

    # --- 2. VALID TYPE BUT NOT FOUND ---
    try:
        with get_db() as (conn, cur):
            cur.execute(
                'SELECT d.donation_id, dn.donor_name, d.donation_date, d.cash_amount '
                'FROM Donations d JOIN Donors dn ON d.donor_id = dn.donor_id '
                'WHERE d.campaign_id = %s ORDER BY d.donation_date DESC;',
                (campaign_id,)
            )
            rows = cur.fetchall()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    if not rows:
        return jsonify({"message": "Not found"}), 404

    donation_list = [
        {
            "donation_id": r[0],
            "donor_name": r[1],
            "donation_date": r[2].strftime('%Y-%m-%d') if r[2] else None,
            "cash_amount": float(r[3]) if r[3] is not None else None
        }
        for r in rows
    ]

    return jsonify(donation_list), 200
