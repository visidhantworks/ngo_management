# app/public_stats.py

from flask import Blueprint, jsonify
import psycopg2
from .db import get_db

public_stats_bp = Blueprint('public_stats', __name__)

@public_stats_bp.route('/api/public-stats', methods=['GET'])
def get_public_stats():
    try:
        with get_db() as (conn, cur):

            # 1. Total Donations Raised
            cur.execute('SELECT SUM(cash_amount) FROM Donations;')
            total_raised = cur.fetchone()[0] or 0

            # 2. Total Volunteers
            cur.execute('SELECT COUNT(*) FROM Volunteers;')
            total_volunteers = cur.fetchone()[0] or 0

            # 3. Active Campaigns
            cur.execute("SELECT COUNT(*) FROM Campaigns WHERE status = 'Active';")
            active_campaigns = cur.fetchone()[0] or 0

    except psycopg2.Error as e:
        return jsonify({"error": "Database query failed", "details": str(e)}), 500

    return jsonify({
        "total_raised": float(total_raised),
        "total_volunteers": total_volunteers,
        "active_campaigns": active_campaigns
    }), 200
