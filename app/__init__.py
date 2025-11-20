# app/__init__.py

from flask import Flask
from flask_cors import CORS
from flask_bcrypt import Bcrypt

# Import database helper
from .db import init_db_pool

# Import Blueprints
from .donors import donors_bp
from .campaigns import campaigns_bp
from .volunteers import volunteers_bp
from .donations import donations_bp
from .donation_items import donation_items_bp
from .beneficiaries import beneficiaries_bp
from .distributions import distributions_bp
from .expenses import expenses_bp
from .events import events_bp
from .tasks import tasks_bp
from .assignments import assignments_bp
from .auth import auth_bp
from .public_stats import public_stats_bp
from .admin import admin_bp


bcrypt = Bcrypt()

def create_app():
    app = Flask(__name__)

    # Enable CORS
    CORS(app)

    # Initialize DB connection pool
    init_db_pool()

    # Initialize bcrypt (password hashing)
    bcrypt.init_app(app)

    # --------------------------
    # Register ALL BLUEPRINTS
    # --------------------------
    app.register_blueprint(donors_bp)
    app.register_blueprint(campaigns_bp)
    app.register_blueprint(volunteers_bp)
    app.register_blueprint(donations_bp)
    app.register_blueprint(donation_items_bp)
    app.register_blueprint(beneficiaries_bp)
    app.register_blueprint(distributions_bp)
    app.register_blueprint(expenses_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(assignments_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(public_stats_bp)
    app.register_blueprint(admin_bp)

    return app
