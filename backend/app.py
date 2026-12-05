import sys
from pathlib import Path

# Ensure project root is importable whether run via `python backend/app.py` or `python -m backend.app`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

from backend.config import Config
from backend.database.db import db
from backend.database.seed import seed_database
from backend.routes.admin import admin_bp
from backend.routes.auth import auth_bp
from backend.routes.orders import orders_bp
from backend.routes.products import products_bp


def create_app(config_override: dict | None = None) -> Flask:
    app = Flask(
        __name__,
        static_folder=str(Config.FRONTEND_DIR),
        static_url_path="",
    )
    app.config.from_object(Config)
    if config_override:
        app.config.update(config_override)

    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        Config.DATABASE_DIR.mkdir(parents=True, exist_ok=True)
        db.create_all()
        if not app.config.get("SKIP_SEED"):
            seed_database()

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "NovaTech E-Commerce API"})

    # Frontend routes
    @app.get("/")
    def serve_index():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/admin")
    @app.get("/admin/")
    def serve_admin_index():
        return send_from_directory(Path(app.static_folder) / "admin", "index.html")

    @app.errorhandler(404)
    def handle_404(err):
        from flask import request

        if request.path.startswith("/api/"):
            return jsonify({"error": "API endpoint not found."}), 404
        return send_from_directory(app.static_folder, "index.html"), 404

    @app.errorhandler(500)
    def handle_500(err):
        from flask import request

        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error."}), 500
        return "Internal server error", 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
