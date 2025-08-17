import queue
import threading
from deep_translator import MyMemoryTranslator


def get_mymemory_supported_languages(lang_type="source"):
    """
    Returns a dictionary of supported languages for MyMemory Translator.
    In a real application, this would ideally be fetched from the API.
    """
    # MyMemoryTranslator supports a wide range of languages.
    # This is a subset for demonstration.
    if lang_type == "source":
        return {
            "English": "en",
            "German": "de",
            "French": "fr",
            "Arabic": "ar",
            "Spanish": "es",
            "Italian": "it",
            "Russian": "ru",
            "Japanese": "ja",
            "Korean": "ko",
            "Portuguese": "pt",
            "Turkish": "tr",
        }
    elif lang_type == "target":
        return {
            "English": "en-US",
            "German": "de-DE",
            "Farsi": "fa-IR",
            "French": "fr-FR",
            "Arabic": "ar-SA",
            "Spanish": "es-ES",
            "Italian": "it-IT",
            "Russian": "ru-RU",
            "Japanese": "ja-JP",
            "Korean": "ko-KR",
            "Portuguese": "pt-PT",
            "Turkish": "tr-TR",
            "Chinese": "zh-CN",
            "Hindi": "hi-IN",
        }
    return {}


def translate_text_ui_mymemory_translator(
    transcription_queue: queue.Queue,
    translation_queue: queue.Queue,
    source_lang: str,
    target_lang: str,
    update_translation_text_callback,
):
    # Map generic language codes to MyMemoryTranslator specific codes
    lang_map = {
        "en": "en-US",
        "de": "de-DE",
        "fa": "fa-IR",
        "ru": "ru-RU",
        "fr": "fr-FR",
        "ar": "ar-SA",
        "es": "es-ES",
        "it": "it-IT",
        "ja": "ja-JP",
        "ko": "ko-KR",
        "pt": "pt-PT",
        "tr": "tr-TR",
        "auto": "auto",  # MyMemoryTranslator supports 'auto' for source language
    }

    # Use the mapped language codes, defaulting to original if not found in map
    mapped_source_lang = lang_map.get(source_lang, source_lang)
    mapped_target_lang = lang_map.get(target_lang, target_lang)

    translator = MyMemoryTranslator(source=mapped_source_lang, target=mapped_target_lang)
    while True:
        text_to_translate = transcription_queue.get()
        if text_to_translate is None:
            break
        try:
            translated_text = translator.translate(text_to_translate)
            translation_queue.put(translated_text)
            update_translation_text_callback(translated_text)
        except Exception as e:
            print(f"MyMemoryTranslator Error: {e}")
            update_translation_text_callback(f"Translation Error: {e}")
    print("MyMemoryTranslator service stopped.")
