import os
from app import create_app

config_name = os.environ.get("FLASK_CONFIG")
app = create_app(config_name)

if __name__ == "__main__":
    # Public/production deployments must set FLASK_CONFIG=production and never use debug.
    debug = app.config.get("DEBUG", False)
    host = os.environ.get("FLASK_RUN_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_RUN_PORT", "5000"))
    app.run(host=host, port=port, debug=debug)
