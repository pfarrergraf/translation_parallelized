import asyncio
import json
import logging
import queue
import socket
from pathlib import Path
import weakref
import base64

from aiohttp import web, WSMsgType
import aiohttp_jinja2
import jinja2

# Corrected imports
from src.engine import TranslationEngine
from src.audio_handler import get_input_devices
from src.context_processors import global_vars_processor
from src.config import DEEPL_AUTH_KEY, ELEVENLABS_API_KEY, TTS_VOICES, TTS_MODELS
from src.settings_manager import load_settings, save_settings

logging.basicConfig(level=logging.INFO)
logging.getLogger("aiohttp").setLevel(logging.WARNING)

# The initial state now acts as a default template
app_state = {
    "engine": None,
    "is_running": False,
    "broadcaster_task": None,
    "audio_stream_queue": None,
    "audio_websockets": weakref.WeakSet(),
    "conference_name": "Live Event",
    "model_size": "base",
    "blocksize": 512,
    "input_device_name": None,  # Will be loaded from settings
    "input_device_id": None,  # Will be loaded from settings
    "input_device_host_api": None,  # Will be loaded from settings
    "source_lang": "en",  # Will be loaded
    "output_channels": [],  # Will be loaded
    "tts_voice_id": "Im2Ohyl69T6AzstyhhQJ",
    "tts_model_id": "eleven_multilingual_v2",
    "deepl_available": bool(DEEPL_AUTH_KEY),
    "elevenlabs_available": bool(ELEVENLABS_API_KEY),
}


def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip_address = s.getsockname()[0]
        s.close()
        return ip_address
    except Exception as e:
        print(f"Error getting local IP address: {e}")
        return "127.0.0.1"


async def on_startup(app):
    """
    Load settings from file and initialize the translation engine.
    """
    global app_state
    saved_settings = load_settings()
    # Merge saved settings into the default app_state
    app_state.update(saved_settings)

    loop = asyncio.get_running_loop()
    app["websockets"] = weakref.WeakSet()

    def engine_update_callback(event_type, data):
        asyncio.run_coroutine_threadsafe(broadcast_to_clients(app["websockets"], event_type, data), loop)

    app_state["engine"] = TranslationEngine(status_update_callback=engine_update_callback)
    app["engine"] = app_state["engine"]


# (broadcaster_async and broadcast_to_clients remain the same)
async def broadcast_to_clients(ws_set, event_type, data):
    message = json.dumps({"type": event_type, "data": data})
    for ws in ws_set:
        try:
            await ws.send_str(message)
        except Exception as e:
            logging.error(f"Error sending to WS: {e}")


async def broadcaster_async():
    loop = asyncio.get_running_loop()
    logging.info("[Broadcaster] Starting...")
    while True:
        try:
            item = await loop.run_in_executor(None, lambda: app_state["audio_stream_queue"].get(timeout=1))
            if item is None:
                logging.info("[Broadcaster] Stop signal received.")
                break

            if not isinstance(item, tuple) or len(item) != 2:
                logging.warning(f"[Broadcaster] Skipping invalid item: {item}")
                continue
            index, audio_data = item
            audio_b64 = base64.b64encode(audio_data).decode("utf-8")
            message = json.dumps({"type": "audio_chunk", "data": {"index": index, "audio": audio_b64}})

            for ws in list(app_state["audio_websockets"]):
                asyncio.create_task(ws.send_str(message))

        except queue.Empty:
            await asyncio.sleep(0.01)
        except asyncio.CancelledError:
            logging.info("[Broadcaster] Task cancelled.")
            break
        except Exception as e:
            logging.error(f"[Broadcaster] Error: {e}", exc_info=True)
    logging.info("[Broadcaster] Stopped.")


async def index_handler(request):
    return aiohttp_jinja2.render_template("index.html", request, {})


async def dashboard_handler(request):
    return aiohttp_jinja2.render_template("dashboard.html", request, app_state)


async def settings_handler(request):
    # Pass the lists of voices and models directly to the template
    return aiohttp_jinja2.render_template(
        "settings.html",
        request,
        {
            "TTS_VOICES": TTS_VOICES,
            "TTS_MODELS": TTS_MODELS,
        },
    )


# (listener_handler, websocket_handler, audio_websocket_handler remain mostly the same)
async def listener_handler(request):
    selected_lang = request.query.get("lang")
    conference_name = app_state.get("conference_name", "Live Event")

    if not app_state["is_running"]:
        return aiohttp_jinja2.render_template("listener_not_active.html", request, {})

    active_config = app_state.get("active_translation_config")
    if not active_config:
        return aiohttp_jinja2.render_template("listener_not_active.html", request, {})

    raw_targets = active_config.get("targets", [])
    target_languages = [
        t["lang"] if isinstance(t, dict) and "lang" in t else t for t in raw_targets if isinstance(t, (dict, str))
    ]

    if not selected_lang:
        # If no language is selected, show the channel selection page.
        if not target_languages:
            return aiohttp_jinja2.render_template(
                "listener_not_active.html",
                request,
                {"message": "The conference is running, but no output languages are configured."},
            )

        engine = app_state["engine"]
        lang_options = [
            {"name": next((n for n, c in engine.unified_target_languages.items() if c == code), code), "code": code}
            for code in target_languages
        ]

        return aiohttp_jinja2.render_template(
            "channel_selection.html",
            request,
            {"languages": lang_options, "conference_name": conference_name},
        )

    # If a language is selected, proceed to the listener page.
    if selected_lang not in target_languages:
        return web.Response(text="Invalid language selected", status=400)

    lang_index = target_languages.index(selected_lang)
    engine = app_state["engine"]
    lang_name = next((n for n, c in engine.unified_target_languages.items() if c == selected_lang), selected_lang)

    context = {
        "hostname": request.host,
        "conference_name": conference_name,
        "selected_lang_index": lang_index,
        "selected_lang_name": lang_name,
        "selected_lang": selected_lang,  # Pass the code for the JS
    }
    return aiohttp_jinja2.render_template("listener.html", request, context)


async def websocket_handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    request.app["websockets"].add(ws)
    try:
        async for msg in ws:
            pass
    finally:
        request.app["websockets"].discard(ws)
    return ws


async def audio_websocket_handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    app_state["audio_websockets"].add(ws)
    logging.info(f"New audio listener connected. Total: {len(app_state['audio_websockets'])}")
    try:
        async for msg in ws:
            pass
    finally:
        app_state["audio_websockets"].discard(ws)
        logging.info(f"Audio listener disconnected. Total: {len(app_state['audio_websockets'])}")
    return ws


async def get_config_handler(request):
    """
    Returns the initial configuration needed by the UI, including saved state.
    """
    engine = app_state["engine"]
    ip_address = get_local_ip()
    listener_url = f"http://{ip_address}:{request.url.port}/listen"

    return web.json_response(
        {
            # Dynamic data
            "is_running": app_state["is_running"],
            "input_devices": get_input_devices(),
            "languages_source": engine.unified_source_languages,
            "languages_target": engine.unified_target_languages,
            "deepl_available": app_state["deepl_available"],
            "elevenlabs_available": app_state["elevenlabs_available"],
            "listener_url": listener_url,
            # Saved state
            "conference_name": app_state["conference_name"],
            "input_device_name": app_state["input_device_name"],
            "input_device_id": app_state["input_device_id"],
            "input_device_host_api": app_state.get("input_device_host_api"),
            "source_lang": app_state["source_lang"],
            "output_channels": app_state["output_channels"],
            "model_size": app_state["model_size"],
            "blocksize": app_state["blocksize"],
            "tts_voice_id": app_state["tts_voice_id"],
            "tts_model_id": app_state["tts_model_id"],
        }
    )


async def save_settings_handler(request):
    """
    Receives settings from the UI, updates the app_state, and saves to file.
    """
    global app_state
    data = await request.json()

    # Update state with received data
    for key, value in data.items():
        if key in app_state:
            app_state[key] = value

    save_settings(app_state)
    logging.info("Settings saved successfully.")
    return web.json_response({"status": "ok", "message": "Settings saved"})


async def start_translation_handler(request):
    if app_state["is_running"]:
        return web.json_response({"status": "error", "message": "Already running"}, status=400)

    # The config is now the current app state
    config = {
        "input_device_name": app_state["input_device_name"],
        "input_device_id": app_state["input_device_id"],
        "input_device_host_api": app_state.get("input_device_host_api"),
        "source_lang": app_state["source_lang"],
        "targets": [{"lang": ch} if isinstance(ch, str) else ch for ch in app_state.get("output_channels", [])],
        "conference_name": app_state["conference_name"],
        "enable_tts": True,  # Hardcoded for now
        "model_size": app_state["model_size"],
        "blocksize": app_state["blocksize"],
        "tts_voice_id": app_state["tts_voice_id"],
        "tts_model_id": app_state["tts_model_id"],
    }

    logging.info(f"Received start request with config: {config}")
    app_state["active_translation_config"] = config
    app_state["is_running"] = True

    # Listener URL generation
    ip_address = get_local_ip()
    listener_url = f"http://{ip_address}:{request.url.port}/listen"

    await broadcast_to_clients(
        request.app["websockets"], "conference_update", {"name": app_state["conference_name"], "url": listener_url}
    )

    app_state["audio_stream_queue"] = queue.Queue()
    app_state["broadcaster_task"] = asyncio.create_task(broadcaster_async())

    # Pass the config to the engine start method
    engine = app_state["engine"]
    await asyncio.get_running_loop().run_in_executor(None, engine.start, config, app_state["audio_stream_queue"])
    return web.json_response({"status": "ok", "message": "Translation started"})


async def stop_translation_handler(request):
    if not app_state["is_running"]:
        return web.json_response({"status": "error", "message": "Not running"}, status=400)
    logging.info("Received stop request.")
    engine = app_state["engine"]
    await asyncio.get_running_loop().run_in_executor(None, engine.stop)

    if app_state["broadcaster_task"]:
        app_state["audio_stream_queue"].put(None)
        try:
            await asyncio.wait_for(app_state["broadcaster_task"], timeout=2.0)
        except (asyncio.TimeoutError, asyncio.CancelledError):
            pass
        app_state["broadcaster_task"] = None

    for ws in list(app_state["audio_websockets"]):
        await ws.close(code=1000, message="Stream ended")
    app_state["audio_websockets"].clear()

    app_state["is_running"] = False
    app_state["active_translation_config"] = None
    return web.json_response({"status": "ok", "message": "Translation stopped"})


async def get_audio_devices_handler(request):
    """
    Returns a list of available audio input devices.
    """
    try:
        devices = get_input_devices()
        return web.json_response(devices)
    except Exception as e:
        logging.error(f"Error getting audio devices: {e}")
        return web.json_response({"error": "Failed to retrieve audio devices"}, status=500)


def create_app(project_root: Path):
    app = web.Application()
    aiohttp_jinja2.setup(
        app,
        loader=jinja2.FileSystemLoader(str(project_root / "templates")),
        context_processors=[aiohttp_jinja2.request_processor, global_vars_processor],
    )
    app.on_startup.append(on_startup)
    app.router.add_static("/static", path=str(project_root / "static"), name="static")
    app.router.add_get("/", index_handler, name="index")
    app.router.add_get("/dashboard", dashboard_handler, name="dashboard")
    app.router.add_get("/settings", settings_handler, name="settings")
    app.router.add_get("/listen", listener_handler, name="listen")
    app.router.add_get("/ws/status", websocket_handler, name="ws_status")
    app.router.add_get("/ws/audio", audio_websocket_handler, name="ws_audio")
    # API Routes
    app.router.add_get("/api/config", get_config_handler, name="api_config")
    app.router.add_post("/api/settings", save_settings_handler, name="save_settings")
    app.router.add_post("/api/start", start_translation_handler, name="api_start")
    app.router.add_post("/api/stop", stop_translation_handler, name="api_stop")
    app.router.add_get("/api/get_audio_devices", get_audio_devices_handler, name="api_get_audio_devices")
    return app