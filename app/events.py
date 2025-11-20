# app/events.py
import psycopg2
from flask import Blueprint, request, jsonify
from .db import get_db
from .utils import bad_request

events_bp = Blueprint('events', __name__)

# CREATE a new event
@events_bp.route('', methods=['POST'])
def add_event():
    data = request.get_json() or {}
    required = ["event_name", "description", "location", "event_date"]

    if not all(k in data for k in required):
        return bad_request("event_name, description, location, event_date are required")

    try:
        with get_db() as (conn, cur):
            cur.execute(
                '''
                INSERT INTO Events (event_name, description, location, event_date)
                VALUES (%s, %s, %s, %s)
                RETURNING event_id;
                ''',
                (
                    data.get("event_name"),
                    data.get("description"),
                    data.get("location"),
                    data.get("event_date"),
                )
            )
            new_event_id = cur.fetchone()[0]

    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    return jsonify({
        "message": "Event created successfully!",
        "event_id": new_event_id
    }), 201


# READ all events
@events_bp.route('', methods=['GET'])
def get_all_events():
    try:
        with get_db() as (conn, cur):
            cur.execute(
                '''
                SELECT event_id, event_name, location, event_date 
                FROM Events 
                ORDER BY event_date DESC;
                '''
            )
            rows = cur.fetchall()

    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    events_list = [
        {
            "event_id": row[0],
            "event_name": row[1],
            "location": row[2],
            "event_date": row[3].strftime('%Y-%m-%d %H:%M:%S') if row[3] else None
        }
        for row in rows
    ]

    return jsonify(events_list), 200
