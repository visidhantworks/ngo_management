# app/admin.py
from flask import Blueprint, jsonify
import psycopg2
from .db import get_db

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/api/users', methods=['GET'])
def get_all_users():
    # TODO: Restrict this endpoint to only 'Owner' role once auth is added

    try:
        with get_db() as (conn, cur):
            cur.execute('SELECT user_id, email, role, created_at FROM Users ORDER BY user_id;')
            rows = cur.fetchall()

    except psycopg2.Error as e:
        return jsonify({"error": "Database error fetching users", "details": str(e)}), 500

    users = []
    for row in rows:
        users.append({
            "user_id": row[0],
            "email": row[1],
            "role": row[2],
            "created_at": row[3].strftime('%Y-%m-%d %H:%M:%S')
        })

    return jsonify(users), 200
