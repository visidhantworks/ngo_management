# app/tasks.py
import psycopg2
from flask import Blueprint, request, jsonify
from .db import get_db
from .utils import bad_request

tasks_bp = Blueprint('tasks', __name__)

# CREATE a new task for a specific event
@tasks_bp.route('/<int:event_id>/tasks', methods=['POST'])
def add_task(event_id):
    data = request.get_json() or {}
    required = ['task_name', 'description']
    if not all(k in data for k in required):
        return bad_request("task_name and description are required")

    try:
        with get_db() as (conn, cur):
            cur.execute(
                '''
                INSERT INTO Tasks (event_id, task_name, description, status)
                VALUES (%s, %s, %s, %s)
                RETURNING task_id;
                ''',
                (
                    event_id,
                    data.get("task_name"),
                    data.get("description"),
                    data.get("status", "To Do")
                )
            )
            new_task_id = cur.fetchone()[0]

    except psycopg2.Error as e:
        return jsonify({
            "error": "Database error",
            "details": str(e)
        }), 500

    return jsonify({
        "message": "Task created successfully!",
        "task_id": new_task_id
    }), 201


# READ all tasks for a specific event
@tasks_bp.route('/<int:event_id>/tasks', methods=['GET'])
def get_tasks_for_event(event_id):
    try:
        with get_db() as (conn, cur):
            cur.execute(
                '''
                SELECT task_id, task_name, description, status
                FROM Tasks
                WHERE event_id = %s
                ORDER BY task_id;
                ''',
                (event_id,)
            )
            rows = cur.fetchall()

    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    task_list = [
        {
            "task_id": row[0],
            "task_name": row[1],
            "description": row[2],
            "status": row[3]
        }
        for row in rows
    ]

    return jsonify(task_list), 200
