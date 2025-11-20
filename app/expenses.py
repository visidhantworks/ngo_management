# app/expenses.py
import psycopg2
from flask import Blueprint, request, jsonify
from .db import get_db
from .utils import bad_request

expenses_bp = Blueprint('expenses', __name__)

# CREATE a new expense record
@expenses_bp.route('', methods=['POST'])
def add_expense():
    data = request.get_json() or {}
    required = ['expense_category', 'description', 'amount', 'expense_date']
    if not all(k in data for k in required):
        return bad_request("expense_category, description, amount, expense_date are required")

    try:
        with get_db() as (conn, cur):
            cur.execute(
                '''
                INSERT INTO Expenses (campaign_id, expense_category, description, amount, expense_date, receipt_url)
                VALUES (%s, %s, %s, %s, %s, %s) RETURNING expense_id;
                ''',
                (
                    data.get('campaign_id'),
                    data.get('expense_category'),
                    data.get('description'),
                    data.get('amount'),
                    data.get('expense_date'),
                    data.get('receipt_url')
                )
            )
            new_expense_id = cur.fetchone()[0]
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    return jsonify({"message": "Expense recorded successfully!", "expense_id": new_expense_id}), 201


# READ all expenses (joined with campaigns)
@expenses_bp.route('', methods=['GET'])
def get_all_expenses():
    try:
        with get_db() as (conn, cur):
            cur.execute('''
                SELECT e.expense_id, c.campaign_name, e.expense_category, e.description, e.amount, e.expense_date
                FROM Expenses e
                LEFT JOIN Campaigns c ON e.campaign_id = c.campaign_id
                ORDER BY e.expense_date DESC;
            ''')
            rows = cur.fetchall()
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    expense_list = []
    for row in rows:
        expense_list.append({
            "expense_id": row[0],
            "campaign_name": row[1] if row[1] else "General Expense",
            "expense_category": row[2],
            "description": row[3],
            "amount": float(row[4]) if row[4] is not None else None,
            "expense_date": row[5].strftime('%Y-%m-%d') if row[5] else None
        })
    return jsonify(expense_list), 200
