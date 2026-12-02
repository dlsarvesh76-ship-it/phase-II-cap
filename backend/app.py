"""
Application Factory & WSGI Entry Point.
Initializes the Flask REST API application, loads configuration,
registers Blueprints, configures CORS, and registers centralized error handling.
"""
import os
import sys
from pathlib import Path
from flask import Flask, request, send_from_directory
from flask_cors import CORS

# Add backend directory to sys.path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import get_config
from utils.response import api_response
from utils.logger import logger
from database.db_connection import test_db_connection
from middleware.error_handler import register_error_handlers

# Import Blueprints
from routes.auth_routes import auth_bp
from routes.client_routes import client_bp
from routes.employee_routes import employee_bp
from routes.admin_routes import admin_bp
from routes.policy_routes import policy_bp
from routes.rating_routes import rating_bp
from routes.review_routes import review_bp
from routes.selection_routes import selection_bp
from routes.chatbot_routes import chatbot_bp
from routes.activity_routes import activity_bp


def create_app(config_class=None):
    """Factory function to build and configure the Flask WSGI REST API application."""
    app = Flask(__name__)

    # Load configuration
    cfg = config_class() if config_class else get_config()
    app.config.from_object(cfg)

    # Enable Cross-Origin Resource Sharing (CORS)
    CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)

    # Register Blueprints with canonical and plural aliases for full compatibility
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(client_bp, url_prefix='/api/client')
    app.register_blueprint(client_bp, url_prefix='/api/clients', name='clients_bp')
    app.register_blueprint(employee_bp, url_prefix='/api/employee')
    app.register_blueprint(employee_bp, url_prefix='/api/employees', name='employees_bp')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(policy_bp, url_prefix='/api/policies')
    app.register_blueprint(rating_bp, url_prefix='/api/ratings')
    app.register_blueprint(review_bp, url_prefix='/api/reviews')
    app.register_blueprint(selection_bp, url_prefix='/api/selections')
    app.register_blueprint(chatbot_bp, url_prefix='/api/chatbot')
    app.register_blueprint(activity_bp, url_prefix='/api/activity')
    app.register_blueprint(activity_bp, url_prefix='/api/activities', name='activities_bp')

    # Register Centralized Error Handling
    register_error_handlers(app)

    FRONTEND_DIR = BASE_DIR.parent / 'frontend'

    # Root API / Frontend Landing Page Handler
    @app.route('/', methods=['GET'])
    def root_handler():
        if request.headers.get('Accept') == 'application/json' or request.args.get('format') == 'json':
            return api_response(
                success=True,
                data={
                    "service": "Policy Info Website for Banking Clients - REST API",
                    "version": "1.0.0",
                    "endpoints": {
                        "auth": "/api/auth",
                        "client": "/api/client",
                        "employee": "/api/employee",
                        "admin": "/api/admin",
                        "policies": "/api/policies",
                        "ratings": "/api/ratings",
                        "reviews": "/api/reviews",
                        "selections": "/api/selections",
                        "chatbot": "/api/chatbot",
                        "activity": "/api/activity",
                        "health": "/api/health"
                    }
                },
                message="Banking Policy REST API is running.",
                status_code=200
            )

        if (FRONTEND_DIR / 'index.html').is_file():
            return send_from_directory(FRONTEND_DIR, 'index.html')

        return api_response(
            success=True,
            data={"service": "Policy Info Website for Banking Clients - REST API", "version": "1.0.0"},
            message="Banking Policy REST API is running.",
            status_code=200
        )

    # API Discovery alias
    @app.route('/api', methods=['GET'])
    def api_discovery():
        return api_response(
            success=True,
            data={
                "service": "Policy Info Website for Banking Clients - REST API",
                "version": "1.0.0",
                "endpoints": {
                    "auth": "/api/auth",
                    "client": "/api/client",
                    "employee": "/api/employee",
                    "admin": "/api/admin",
                    "policies": "/api/policies",
                    "ratings": "/api/ratings",
                    "reviews": "/api/reviews",
                    "selections": "/api/selections",
                    "chatbot": "/api/chatbot",
                    "activity": "/api/activity",
                    "health": "/api/health"
                }
            },
            message="Banking Policy REST API is running.",
            status_code=200
        )

    # Serve Frontend Static Assets and HTML Views
    @app.route('/<path:filename>', methods=['GET'])
    def serve_frontend(filename):
        if filename.startswith('api/'):
            return api_response(success=False, message=f"Endpoint /{filename} not found.", error="NOT_FOUND", status_code=404)

        # Normalize filename: strip optional 'frontend/' prefix so both /frontend/... and /... work
        rel_filename = filename[9:] if filename.startswith('frontend/') else filename

        target = FRONTEND_DIR / rel_filename
        if target.is_file():
            return send_from_directory(FRONTEND_DIR, rel_filename)

        if (FRONTEND_DIR / f"{rel_filename}.html").is_file():
            return send_from_directory(FRONTEND_DIR, f"{rel_filename}.html")

        if (FRONTEND_DIR / rel_filename / 'dashboard.html').is_file():
            return send_from_directory(FRONTEND_DIR / filename, 'dashboard.html')

        if (FRONTEND_DIR / rel_filename / 'index.html').is_file():
            return send_from_directory(FRONTEND_DIR / filename, 'index.html')

        return api_response(success=False, message=f"Resource /{filename} not found.", error="NOT_FOUND", status_code=404)

    # Health Check & Diagnostics Endpoint
    @app.route('/api/health', methods=['GET'])
    def health_check():
        db_online, db_status = test_db_connection()
        return api_response(
            success=True,
            data={
                "service": "Banking Policy Information Platform API",
                "version": "1.0.0",
                "database_online": db_online,
                "database_message": db_status
            },
            message="Health check completed successfully.",
            status_code=200 if db_online else 503
        )

    return app


app = create_app()

if __name__ == '__main__':
    cfg = get_config()
    logger.info("=" * 60)
    logger.info(" POLICY INFO WEBSITE FOR BANKING CLIENTS - BACKEND SERVER")
    logger.info(f" Environment : {cfg.FLASK_ENV}")
    logger.info(f" Host / Port : http://127.0.0.1:5000")
    logger.info(f" Database    : {cfg.MYSQL_DB} on {cfg.MYSQL_HOST}:{cfg.MYSQL_PORT}")
    logger.info("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=cfg.DEBUG)
