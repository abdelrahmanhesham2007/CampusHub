import os
import secrets
from pathlib import Path
from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect
import db
import auth
import assignments
import courses

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get('SECRET_KEY') or secrets.token_hex(32),
        DATABASE=str(Path(app.instance_path) / 'campushub.sqlite3'),
    )
    if test_config:
        app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    CSRFProtect(app)
    app.register_blueprint(auth.bp)

    @app.get('/')
    def home():
        return render_template('home.html')

    # Each member will register their own blueprint here through a PR.
    # To minimize conflicts, register blueprints one at a time after review.
    app.register_blueprint(assignments.bp)
    app.register_blueprint(courses.bp)
    with app.app_context():
        db.init_db()
    return app


if __name__ == '__main__':
    create_app().run()
