from blueprints.admin import bp as admin_bp
from blueprints.ai_tools import bp as ai_bp
from blueprints.analytics import bp as analytics_bp
from blueprints.auth import bp as auth_bp
from blueprints.campaigns import bp as campaigns_bp
from blueprints.dashboard import bp as dashboard_bp
from blueprints.main import bp as main_bp
from blueprints.workspace import bp as workspace_bp
from blueprints.studio import bp as studio_bp


def register_blueprints(app):
    for blueprint in (
        main_bp, auth_bp, workspace_bp, studio_bp, dashboard_bp, campaigns_bp,
        ai_bp, analytics_bp, admin_bp,
    ):
        app.register_blueprint(blueprint)
