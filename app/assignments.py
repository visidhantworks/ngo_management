# app/assignments.py
import psycopg2
from psycopg2 import IntegrityError
from flask import Blueprint, request, jsonify
from .db import get_db
from .utils import bad_request

assignments_bp = Blueprint('assignments', __name__)

# CREATE a new volunteer assignment (same URL: POST /assignments)
@assignments_bp.route('/assignments', methods=['POST'])
def add_volunteer_assignment():
    data = request.get_json() or {}
    required = ['volunteer_id', 'task_id']
    if not all(k in data for k in required):
        return bad_request('volunteer_id and task_id are required')

    try:
        with get_db() as (conn, cur):
            cur.execute(
                'INSERT INTO Volunteer_Assignments (volunteer_id, task_id, assignment_date, notes) '
                'VALUES (%s, %s, %s, %s) RETURNING assignment_id;',
                (
                    data.get('volunteer_id'),
                    data.get('task_id'),
                    data.get('assignment_date'),
                    data.get('notes')
                )
            )
            new_assignment_id = cur.fetchone()[0]
    except IntegrityError as e:
        # foreign key violation or other integrity constraint
        # Try to provide a helpful message if available
        detail = getattr(e, 'diag', None)
        msg = detail.message_detail if detail and hasattr(detail, 'message_detail') else str(e)
        return jsonify({"message": f"Error creating assignment: {msg}"}), 400
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    return jsonify({"message": "Volunteer assigned to task successfully!", "assignment_id": new_assignment_id}), 201


# READ all assignments for a specific volunteer
# (keeps the same URL: GET /volunteers/<id>/assignments)
@assignments_bp.route('/volunteers/<int:volunteer_id>/assignments', methods=['GET'])
def get_assignments_for_volunteer(volunteer_id):
    try:
        with get_db() as (conn, cur):
            cur.execute('''
                SELECT va.assignment_id, t.task_name, e.event_name, va.assignment_date, va.notes
                FROM Volunteer_Assignments va
                JOIN Tasks t ON va.task_id = t.task_id
                JOIN Events e ON t.event_id = e.event_id
                WHERE va.volunteer_id = %s
                ORDER BY va.assignment_date DESC;
            ''', (volunteer_id,))
            rows = cur.fetchall()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    assignment_list = [
        {
            "assignment_id": r[0],
            "task_name": r[1],
            "event_name": r[2],
            "assignment_date": r[3].strftime('%Y-%m-%d') if r[3] else None,
            "notes": r[4]
        }
        for r in rows
    ]
    return jsonify(assignment_list), 200


# READ all volunteers assigned to a specific task
# (keeps the same URL: GET /tasks/<id>/volunteers)
@assignments_bp.route('/tasks/<int:task_id>/volunteers', methods=['GET'])
def get_volunteers_for_task(task_id):
    try:
        with get_db() as (conn, cur):
            cur.execute('''
                SELECT va.assignment_id, v.volunteer_name, v.email, va.assignment_date, va.notes
                FROM Volunteer_Assignments va
                JOIN Volunteers v ON va.volunteer_id = v.volunteer_id
                WHERE va.task_id = %s
                ORDER BY v.volunteer_name;
            ''', (task_id,))
            rows = cur.fetchall()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    volunteer_list = [
        {
            "assignment_id": r[0],
            "volunteer_name": r[1],
            "email": r[2],
            "assignment_date": r[3].strftime('%Y-%m-%d') if r[3] else None,
            "notes": r[4]
        }
        for r in rows
    ]
    return jsonify(volunteer_list), 200
