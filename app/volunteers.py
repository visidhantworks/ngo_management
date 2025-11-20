# app/volunteers.py
import psycopg2
from flask import Blueprint, request, jsonify
from .db import get_db
from .utils import bad_request

volunteers_bp = Blueprint('volunteers', __name__)

# CREATE a new volunteer
@volunteers_bp.route('', methods=['POST'])
def add_volunteer():
    data = request.get_json() or {}
    required = ['volunteer_name', 'email']
    if not all(k in data for k in required):
        return bad_request('volunteer_name and email are required')

    try:
        with get_db() as (conn, cur):
            cur.execute(
                'INSERT INTO Volunteers (volunteer_name, email, phone_number, skills) '
                'VALUES (%s, %s, %s, %s) RETURNING volunteer_id;',
                (
                    data.get('volunteer_name'),
                    data.get('email'),
                    data.get('phone_number'),
                    data.get('skills')
                )
            )
            new_volunteer_id = cur.fetchone()[0]
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    return jsonify({"message": "Volunteer added successfully!", "volunteer_id": new_volunteer_id}), 201


# READ all volunteers
@volunteers_bp.route('', methods=['GET'])
def get_all_volunteers():
    try:
        with get_db() as (conn, cur):
            cur.execute('SELECT volunteer_id, volunteer_name, email, skills FROM Volunteers ORDER BY volunteer_name;')
            rows = cur.fetchall()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    volunteer_list = [
        {"volunteer_id": row[0], "volunteer_name": row[1], "email": row[2], "skills": row[3]}
        for row in rows
    ]
    return jsonify(volunteer_list), 200


# READ a single volunteer by ID
@volunteers_bp.route('/<int:volunteer_id>', methods=['GET'])
def get_volunteer(volunteer_id):
    try:
        with get_db() as (conn, cur):
            cur.execute('SELECT * FROM Volunteers WHERE volunteer_id = %s;', (volunteer_id,))
            volunteer = cur.fetchone()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    if volunteer:
        volunteer_data = {
            "volunteer_id": volunteer[0],
            "volunteer_name": volunteer[1],
            "email": volunteer[2],
            "phone_number": volunteer[3],
            "skills": volunteer[4],
            "join_date": volunteer[5].strftime('%Y-%m-%d') if volunteer[5] else None,
            "user_id": volunteer[6]
        }
        return jsonify(volunteer_data), 200
    else:
        return jsonify({"message": "Volunteer not found"}), 404


# UPDATE a volunteer's information
@volunteers_bp.route('/<int:volunteer_id>', methods=['PUT'])
def update_volunteer(volunteer_id):
    data = request.get_json() or {}
    # optional: validate fields here

    try:
        with get_db() as (conn, cur):
            cur.execute(
                'UPDATE Volunteers SET volunteer_name = %s, email = %s, phone_number = %s, skills = %s WHERE volunteer_id = %s;',
                (
                    data.get('volunteer_name'),
                    data.get('email'),
                    data.get('phone_number'),
                    data.get('skills'),
                    volunteer_id
                )
            )
            updated_rows = cur.rowcount
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    if updated_rows > 0:
        return jsonify({"message": f"Volunteer {volunteer_id} updated successfully!"}), 200
    else:
        return jsonify({"message": "Volunteer not found"}), 404


# DELETE a volunteer
@volunteers_bp.route('/<int:volunteer_id>', methods=['DELETE'])
def delete_volunteer(volunteer_id):
    try:
        with get_db() as (conn, cur):
            cur.execute('DELETE FROM Volunteers WHERE volunteer_id = %s;', (volunteer_id,))
            deleted_rows = cur.rowcount
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    if deleted_rows > 0:
        return jsonify({"message": f"Volunteer {volunteer_id} deleted successfully."}), 200
    else:
        return jsonify({"message": "Volunteer not found"}), 404
