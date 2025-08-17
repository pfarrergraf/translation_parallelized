import json
import os
import logging

# Define the path for the settings file in the project root
SETTINGS_FILE = "settings.json"


def load_settings():
    """
    Loads settings from settings.json.
    Returns a dictionary with the settings, or an empty dict if the file doesn't exist.
    """
    if not os.path.exists(SETTINGS_FILE):
        logging.info(f"'{SETTINGS_FILE}' not found. Using default settings.")
        return {}

    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            settings = json.load(f)
            logging.info(f"Settings loaded successfully from '{SETTINGS_FILE}'.")
            return settings
    except (json.JSONDecodeError, IOError) as e:
        logging.error(f"Error loading settings from '{SETTINGS_FILE}': {e}. Using default settings.")
        return {}


def save_settings(settings_dict):
    """
    Saves the provided dictionary of settings to settings.json.
    """
    # Create a copy to avoid modifying the original dict during iteration
    settings_to_save = settings_dict.copy()

    # Remove non-serializable objects before saving
    if "engine" in settings_to_save:
        del settings_to_save["engine"]
    if "broadcaster_task" in settings_to_save:
        del settings_to_save["broadcaster_task"]
    if "audio_stream_queue" in settings_to_save:
        del settings_to_save["audio_stream_queue"]
    if "active_translation_config" in settings_to_save:
        del settings_to_save["active_translation_config"]

    # WeakSets are not serializable
    settings_to_save.pop("audio_websockets", None)

    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings_to_save, f, indent=4)
            logging.info(f"Settings saved successfully to '{SETTINGS_FILE}'.")
    except IOError as e:
        logging.error(f"Error saving settings to '{SETTINGS_FILE}': {e}")
