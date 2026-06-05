import os
from flask import Flask
from config import Config


def create_app(config_class=Config):
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(__file__), "..", "templates"),
        static_folder=os.path.join(os.path.dirname(__file__), "..", "static"),
    )
    app.config.from_object(config_class)

    from app.db import close_db
    app.teardown_appcontext(close_db)

    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.events import events_bp
    from app.routes.users import users_bp
    from app.routes.venues import venues_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(venues_bp)

    @app.context_processor
    def inject_user():
        from flask import session
        return {
            "current_user_id": session.get("user_id"),
            "current_user_name": session.get("user_name"),
        }

    import pymysql
    from flask import render_template

    @app.errorhandler(pymysql.err.OperationalError)
    def handle_mysql_error(e):
        if e.args and e.args[0] in (1045, 2003, 1049):
            code = e.args[0]
            hints = {
                1045: "MySQL rejected the username or password in your .env file.",
                2003: "Cannot reach MySQL. Is the server running?",
                1049: "Database not found. Run: mysql -u root -p < schema.sql",
            }
            return render_template(
                "errors/db.html",
                message=hints.get(code, str(e)),
                code=code,
            ), 503
        raise e

    return app
