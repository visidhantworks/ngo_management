import psycopg2
from flask import Blueprint, request, jsonify
from .db import get_db
from .utils import bad_request
from datetime import datetime, date

donations_bp = Blueprint('donations', __name__)

ALLOWED_DONATION_TYPES = {"Cash", "Items", "Both"}


# CREATE a new donation
@donations_bp.route('', methods=['POST'])
def add_donation():
    data = request.get_json() or {}
    required = ['donor_id', 'campaign_id']

    # basic required fields
    if not all(k in data for k in required):
        return bad_request('donor_id and campaign_id are required')

    # validate donor_id / campaign_id types
    try:
        donor_id = int(data.get('donor_id'))
    except (TypeError, ValueError):
        return jsonify({"message": "Invalid ID type for donor_id"}), 400

    try:
        campaign_id = int(data.get('campaign_id'))
    except (TypeError, ValueError):
        return jsonify({"message": "Invalid ID type for campaign_id"}), 400

    # donation_date: optional, default to today, else validate format YYYY-MM-DD
    donation_date_raw = data.get('donation_date')
    if donation_date_raw:
        try:
            donation_date = datetime.strptime(donation_date_raw, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            return jsonify({"message": "donation_date must be in YYYY-MM-DD format"}), 400
    else:
        donation_date = date.today()

    # donation_type: optional, but if present must be allowed
    donation_type = data.get('donation_type')
    if donation_type is None:
        # infer default: if cash_amount provided assume Cash, else Items
        donation_type = "Cash" if data.get('cash_amount') is not None else "Items"
    if donation_type not in ALLOWED_DONATION_TYPES:
        return jsonify({"message": f"donation_type must be one of {sorted(ALLOWED_DONATION_TYPES)}"}), 400

    # cash_amount: if donation_type is Cash or Both, validate numeric and > 0
    cash_amount_raw = data.get('cash_amount')
    cash_amount = None
    if donation_type in ("Cash", "Both"):
        if cash_amount_raw is None:
            return jsonify({"message": "cash_amount is required for donation_type 'Cash' or 'Both'"}), 400
        try:
            cash_amount = float(cash_amount_raw)
            if cash_amount <= 0:
                return jsonify({"message": "cash_amount must be greater than 0"}), 400
        except (TypeError, ValueError):
            return jsonify({"message": "cash_amount must be a number"}), 400
    else:
        # Items-only donation - prefer storing null for cash_amount
        cash_amount = None

    notes = data.get('notes')

    # ---------- DB: optional existence checks and insert ----------
    try:
        with get_db() as (conn, cur):
            # Optional: validate donor exists
            cur.execute('SELECT 1 FROM Donors WHERE donor_id = %s;', (donor_id,))
            if cur.fetchone() is None:
                return jsonify({"message": "donor_id not found"}), 400

            # Optional: validate campaign exists
            cur.execute('SELECT 1 FROM Campaigns WHERE campaign_id = %s;', (campaign_id,))
            if cur.fetchone() is None:
                return jsonify({"message": "campaign_id not found"}), 400

            # Insert donation
            cur.execute(
                'INSERT INTO Donations (donor_id, campaign_id, donation_date, donation_type, cash_amount, notes) '
                'VALUES (%s, %s, %s, %s, %s, %s) RETURNING donation_id;',
                (
                    donor_id,
                    campaign_id,
                    donation_date,
                    donation_type,
                    cash_amount,
                    notes,
                )
            )
            new_donation_id = cur.fetchone()[0]
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    return jsonify({"message": "Donation recorded successfully!", "donation_id": new_donation_id}), 201


# READ all donations (joined with donor & campaign names)
@donations_bp.route('', methods=['GET'])
def get_all_donations():
    try:
        with get_db() as (conn, cur):
            cur.execute('''
                SELECT d.donation_id, dn.donor_name, c.campaign_name, d.donation_date, d.donation_type, d.cash_amount
                FROM Donations d
                JOIN Donors dn ON d.donor_id = dn.donor_id
                JOIN Campaigns c ON d.campaign_id = c.campaign_id
                ORDER BY d.donation_date DESC;
            ''')
            rows = cur.fetchall()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    donation_list = []
    for row in rows:
        donation_list.append({
            "donation_id": row[0],
            "donor_name": row[1],
            "campaign_name": row[2],
            "donation_date": row[3].strftime('%Y-%m-%d') if row[3] else None,
            "donation_type": row[4],
            "cash_amount": float(row[5]) if row[5] is not None else None
        })
    return jsonify(donation_list), 200
 
 