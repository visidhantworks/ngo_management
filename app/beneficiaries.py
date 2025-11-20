# app/beneficiaries.py
import psycopg2
from flask import Blueprint, request, jsonify
from .db import get_db
from .utils import bad_request

beneficiaries_bp = Blueprint('beneficiaries', __name__)

# CREATE a new beneficiary
@beneficiaries_bp.route('', methods=['POST'])
def add_beneficiary():
    data = request.get_json() or {}
    required = ['beneficiary_name', 'beneficiary_type', 'contact_info']
    if not all(k in data for k in required):
        return bad_request('beneficiary_name, beneficiary_type and contact_info are required')

    try:
        with get_db() as (conn, cur):
            cur.execute(
                'INSERT INTO Beneficiaries (beneficiary_name, beneficiary_type, contact_info, description) '
                'VALUES (%s, %s, %s, %s) RETURNING beneficiary_id;',
                (
                    data.get('beneficiary_name'),
                    data.get('beneficiary_type'),
                    data.get('contact_info'),
                    data.get('description')
                )
            )
            new_beneficiary_id = cur.fetchone()[0]
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    return jsonify({"message": "Beneficiary added successfully!", "beneficiary_id": new_beneficiary_id}), 201


# READ all beneficiaries
@beneficiaries_bp.route('', methods=['GET'])
def get_all_beneficiaries():
    try:
        with get_db() as (conn, cur):
            cur.execute('SELECT beneficiary_id, beneficiary_name, beneficiary_type, contact_info FROM Beneficiaries ORDER BY beneficiary_name;')
            rows = cur.fetchall()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    beneficiary_list = [
        {"beneficiary_id": r[0], "beneficiary_name": r[1], "beneficiary_type": r[2], "contact_info": r[3]}
        for r in rows
    ]
    return jsonify(beneficiary_list), 200


# READ a single beneficiary by ID
@beneficiaries_bp.route('/<int:beneficiary_id>', methods=['GET'])
def get_beneficiary(beneficiary_id):
    try:
        with get_db() as (conn, cur):
            cur.execute('SELECT * FROM Beneficiaries WHERE beneficiary_id = %s;', (beneficiary_id,))
            b = cur.fetchone()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    if b:
        beneficiary_data = {
            "beneficiary_id": b[0],
            "beneficiary_name": b[1],
            "beneficiary_type": b[2],
            "contact_info": b[3],
            "description": b[4]
        }
        return jsonify(beneficiary_data), 200
    else:
        return jsonify({"message": "Beneficiary not found"}), 404
