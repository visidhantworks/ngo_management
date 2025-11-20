import psycopg2
import jwt
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, current_app
from .db import get_db
from . import bcrypt   # bcrypt initialized in app/__init__.py

auth_bp = Blueprint('auth', __name__)

# settings (tweak as needed)
LOCK_THRESHOLD = 5           # failed attempts before lock
LOCK_MINUTES = 15            # lock duration
JWT_EXP_HOURS = 8

def _generate_jwt(user_id, role):
    payload = {
        "user_id": user_id,
        "role": role,
        "exp": datetime.utcnow() + timedelta(hours=JWT_EXP_HOURS)
    }
    token = jwt.encode(payload, current_app.config['JWT_SECRET'], algorithm=current_app.config['JWT_ALGO'])
    # PyJWT may return bytes on some versions
    if isinstance(token, bytes):
        token = token.decode('utf-8')
    return token


@auth_bp.route('/register', methods=['POST'])
def register_user():
    data = request.get_json() or {}
    email = data.get('email')
    password = data.get('password')
    role = data.get('role', 'Donor')  # default role

    if not email or not password:
        return jsonify({"message": "email and password required"}), 400

    hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')

    try:
        with get_db() as (conn, cur):
            cur.execute(
                'INSERT INTO Users (email, password_hash, role, failed_attempts, locked_until) '
                'VALUES (%s, %s, %s, 0, NULL) RETURNING user_id;',
                (email, hashed_password, role)
            )
            new_user_id = cur.fetchone()[0]
    except psycopg2.IntegrityError:
        # unique constraint violation on email
        return jsonify({"message": "Error: Email already registered."}), 409
    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500

    return jsonify({"message": "User registered successfully!", "user_id": new_user_id}), 201


@auth_bp.route('/login', methods=['POST'])
def login_user():
    data = request.get_json() or {}
    email = data.get('email')
    password_candidate = data.get('password')

    if not email or not password_candidate:
        return jsonify({"message": "email and password required"}), 400

    try:
        with get_db() as (conn, cur):
            cur.execute(
                'SELECT user_id, password_hash, role, failed_attempts, locked_until FROM Users WHERE email = %s;',
                (email,)
            )
            user = cur.fetchone()

            if not user:
                # don't reveal whether email exists
                return jsonify({"message": "Invalid email or password."}), 401

            user_id, password_hash_from_db, role, failed_attempts, locked_until = user

            # check locked_until
            if locked_until and locked_until > datetime.utcnow():
                return jsonify({"message": "Account locked. Try again later."}), 403
            elif locked_until and locked_until <= datetime.utcnow():
                # expired lock — reset counters
                cur.execute('UPDATE Users SET failed_attempts = 0, locked_until = NULL WHERE user_id = %s;', (user_id,))
                failed_attempts = 0

            # verify password
            if bcrypt.check_password_hash(password_hash_from_db, password_candidate):
                # success — reset counters and issue token
                cur.execute('UPDATE Users SET failed_attempts = 0, locked_until = NULL WHERE user_id = %s;', (user_id,))
                token = _generate_jwt(user_id, role)
                return jsonify({"message": "Login successful!", "token": token, "user_id": user_id, "role": role}), 200
            else:
                # failure — increment
                failed_attempts = (failed_attempts or 0) + 1
                if failed_attempts >= LOCK_THRESHOLD:
                    lock_until = datetime.utcnow() + timedelta(minutes=LOCK_MINUTES)
                    cur.execute('UPDATE Users SET failed_attempts = %s, locked_until = %s WHERE user_id = %s;', (failed_attempts, lock_until, user_id))
                    return jsonify({"message": "Account locked due to repeated failures. Try again later."}), 403
                else:
                    cur.execute('UPDATE Users SET failed_attempts = %s WHERE user_id = %s;', (failed_attempts, user_id))
                    return jsonify({"message": "Invalid email or password."}), 401

    except psycopg2.Error as e:
        return jsonify({"error": "Database error", "details": str(e)}), 500
