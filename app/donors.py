import re
import psycopg2
from psycopg2 import IntegrityError
from flask import Blueprint, request, jsonify
from .db import get_db
from .utils import bad_request
from datetime import datetime

donors_bp = Blueprint('donors', __name__)

# Config / validation
ALLOWED_DONOR_TYPES = {"Individual", "Corporate", "Organization", "Anonymous"}
MAX_NAME_LEN = 100
MAX_EMAIL_LEN = 120
MAX_ADDRESS_LEN = 255
PHONE_MIN_LEN = 7
PHONE_MAX_LEN = 15
EMAIL_RE = re.compile(r"^[^@]+@[^@]+\.[^@]+$")


def _validate_email(email):
    if not isinstance(email, str) or not email:
        return False
    if len(email) > MAX_EMAIL_LEN:
        return False
    return EMAIL_RE.match(email) is not None


def _validate_phone(phone):
    if phone is None:
        return True  # optional
    if not isinstance(phone, str):
        return False
    digits = ''.join(ch for ch in phone if ch.isdigit())
    return PHONE_MIN_LEN <= len(digits) <= PHONE_MAX_LEN


def _validate_name(name):
    return isinstance(name, str) and 0 < len(name.strip()) <= MAX_NAME_LEN


def _validate_address(address):
    if address is None:
        return True
    return isinstance(address, str) and len(address) <= MAX_ADDRESS_LEN


# ---------- CREATE a new donor ----------
@donors_bp.route('', methods=['POST'])
def add_donor():
    data = request.get_json() or {}
    required = ['donor_name', 'donor_type', 'email']
    if not all(k in data for k in required):
        return bad_request('donor_name, donor_type and email are required')

    donor_name = data.get('donor_name')
    donor_type = data.get('donor_type')
    email = data.get('email')
    phone = data.get('phone_number')
    address = data.get('address')

    # validations
    if not _validate_name(donor_name):
        return jsonify({"message": f"donor_name required and max {MAX_NAME_LEN} chars"}), 400

    if donor_type not in ALLOWED_DONOR_TYPES:
        return jsonify({"message": f"donor_type must be one of {sorted(ALLOWED_DONOR_TYPES)}"}), 400

    if not _validate_email(email):
        return jsonify({"message": "Invalid email format or too long"}), 400

    if not _validate_phone(phone):
        return jsonify({"message": f"phone_number must be digits (optional) and {PHONE_MIN_LEN}-{PHONE_MAX_LEN} digits"}), 400

    if not _validate_address(address):
        return jsonify({"message": f"address too long (max {MAX_ADDRESS_LEN} chars)"}), 400

    try:
        with get_db() as (conn, cur):
            cur.execute(
                'INSERT INTO Donors (donor_name, donor_type, email, phone_number, address) '
                'VALUES (%s, %s, %s, %s, %s) RETURNING donor_id;',
                (donor_name, donor_type, email, phone, address)
            )
            new_donor_id = cur.fetchone()[0]
    except IntegrityError:
        # assume unique constraint on email
        return jsonify({"message": "Email already registered"}), 409
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    return jsonify({"message": "Donor added successfully!", "donor_id": new_donor_id}), 201


# ---------- READ all donors ----------
@donors_bp.route('', methods=['GET'])
def get_all_donors():
    try:
        with get_db() as (conn, cur):
            cur.execute('SELECT donor_id, donor_name, email FROM Donors ORDER BY donor_name;')
            rows = cur.fetchall()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    donor_list = [{"donor_id": row[0], "donor_name": row[1], "email": row[2]} for row in rows]
    return jsonify(donor_list), 200


# ---------- READ a single donor by ID ----------
@donors_bp.route('/<donor_id>', methods=['GET'])
def get_donor(donor_id):
    # validate ID type
    try:
        donor_id = int(donor_id)
    except (ValueError, TypeError):
        return jsonify({"message": "Invalid ID type"}), 400

    try:
        with get_db() as (conn, cur):
            cur.execute('SELECT * FROM Donors WHERE donor_id = %s;', (donor_id,))
            donor = cur.fetchone()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    if donor:
        donor_data = {
            "donor_id": donor[0],
            "donor_name": donor[1],
            "donor_type": donor[2],
            "email": donor[3],
            "phone_number": donor[4],
            "address": donor[5],
            "registration_date": donor[6].strftime('%Y-%m-%d') if donor[6] else None
        }
        return jsonify(donor_data), 200
    else:
        return jsonify({"message": "Donor not found"}), 404


# ---------- UPDATE a donor's information ----------
@donors_bp.route('/<donor_id>', methods=['PUT'])
def update_donor(donor_id):
    # validate ID type
    try:
        donor_id = int(donor_id)
    except (ValueError, TypeError):
        return jsonify({"message": "Invalid ID type"}), 400

    data = request.get_json() or {}
    # Validate provided fields (at least one might be present)
    donor_name = data.get('donor_name')
    donor_type = data.get('donor_type')
    email = data.get('email')
    phone = data.get('phone_number')
    address = data.get('address')

    if donor_name is not None and not _validate_name(donor_name):
        return jsonify({"message": f"donor_name must be non-empty and max {MAX_NAME_LEN} chars"}), 400

    if donor_type is not None and donor_type not in ALLOWED_DONOR_TYPES:
        return jsonify({"message": f"donor_type must be one of {sorted(ALLOWED_DONOR_TYPES)}"}), 400

    if email is not None and not _validate_email(email):
        return jsonify({"message": "Invalid email format or too long"}), 400

    if phone is not None and not _validate_phone(phone):
        return jsonify({"message": f"phone_number must be digits and {PHONE_MIN_LEN}-{PHONE_MAX_LEN} chars"}), 400

    if address is not None and not _validate_address(address):
        return jsonify({"message": f"address too long (max {MAX_ADDRESS_LEN} chars)"}), 400

    try:
        with get_db() as (conn, cur):
            cur.execute(
                'UPDATE Donors SET donor_name = COALESCE(%s, donor_name), donor_type = COALESCE(%s, donor_type), '
                'email = COALESCE(%s, email), phone_number = COALESCE(%s, phone_number), address = COALESCE(%s, address) '
                'WHERE donor_id = %s;',
                (donor_name, donor_type, email, phone, address, donor_id)
            )
            updated_rows = cur.rowcount

            if updated_rows == 0:
                return jsonify({"message": "Donor not found"}), 404

            # fetch updated row to return
            cur.execute('SELECT * FROM Donors WHERE donor_id = %s;', (donor_id,))
            donor = cur.fetchone()

    except IntegrityError:
        return jsonify({"message": "Email already registered"}), 409
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    donor_data = {
        "donor_id": donor[0],
        "donor_name": donor[1],
        "donor_type": donor[2],
        "email": donor[3],
        "phone_number": donor[4],
        "address": donor[5],
        "registration_date": donor[6].strftime('%Y-%m-%d') if donor[6] else None
    }
    return jsonify({"message": "Donor updated", "donor": donor_data}), 200


# ---------- DELETE a donor ----------
@donors_bp.route('/<donor_id>', methods=['DELETE'])
def delete_donor(donor_id):
    try:
        donor_id = int(donor_id)
    except (ValueError, TypeError):
        return jsonify({"message": "Invalid ID type"}), 400

    try:
        with get_db() as (conn, cur):
            cur.execute('DELETE FROM Donors WHERE donor_id = %s;', (donor_id,))
            deleted_rows = cur.rowcount
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    if deleted_rows > 0:
        return jsonify({"message": f"Donor {donor_id} deleted successfully."}), 200
    else:
        return jsonify({"message": "Donor not found"}), 404
