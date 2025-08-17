import os
import asyncio
import webbrowser
import threading
from aiohttp import web
from pathlib import Path

# Correctly import from the src directory
from src.app import create_app, app_state
from src.config import APP_NAME


def open_browser(port):
    """
    Opens the default web browser to the specified URL.
    """
    url = f"http://127.0.0.1:{port}"
    webbrowser.open_new(url)


if __name__ == "__main__":
    HOST = "0.0.0.0"
    PORT = 5000

    PROJECT_ROOT = Path(__file__).parent.resolve()

    if os.name == "nt":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

    app = create_app(project_root=PROJECT_ROOT)

    # Use a timer to open the browser after a short delay
    threading.Timer(1.5, lambda: open_browser(PORT)).start()

    print("==========================================================")
    print(f"Starting {APP_NAME} on http://{HOST}:{PORT}")
    print("Your browser will open automatically...")
    print("==========================================================")

    # Start the web application, suppressing the default AIOHTTP banner
    web.run_app(app, host=HOST, port=PORT, print=None)