import os
from flask import Flask, render_template, session
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

from config import Config
from database import db
from models import User
from services.seed import seed_initial_data
from services.i18n import SUPPORTED_LANGUAGES, get_translation, localize_explanation

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"
csrf = CSRFProtect()


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    os.makedirs(os.path.join(app.root_path, "instance"), exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from routes.main import main_bp
    from routes.auth import auth_bp
    from routes.farmer import farmer_bp
    from routes.admin import admin_bp
    from routes.reports import reports_bp
    from routes.api import api_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(farmer_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(api_bp)
    csrf.exempt(api_bp)

    @app.context_processor
    def inject_i18n():
        lang = session.get("lang", "en")
        if lang not in SUPPORTED_LANGUAGES:
            lang = "en"
        return {
            "t": lambda key: get_translation(lang, key),
            "t_exp": lambda text: localize_explanation(text, lang),
            "current_lang": lang,
            "supported_languages": SUPPORTED_LANGUAGES,
        }

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("errors/404.html"), 404

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            seed_initial_data()

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
