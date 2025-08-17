import time
from deep_translator import GoogleTranslator


def get_google_supported_languages(lang_type="source"):
    """
    Returns a dictionary of supported languages for Google Translator.
    In a real application, this would ideally be fetched from the API.
    """
    if lang_type == "source":
        return {
            "English": "en",
            "German": "de",
            "Farsi": "fa",
            "French": "fr",
            "Spanish": "es",
            "Italian": "it",
            "Russian": "ru",
            "Japanese": "ja",
            "Korean": "ko",
        }
    elif lang_type == "target":
        return {
            "English": "en",
            "German": "de",
            "Farsi": "fa",
            "French": "fr",
            "Spanish": "es",
            "Italian": "it",
            "Russian": "ru",
            "Japanese": "ja",
            "Korean": "ko",
        }
    return {}


def translate_text_ui_google_translator(
    transcription_q,
    translation_q,
    source_lang,
    target_lang,
    update_ui_callback,
):
    # Using GoogleTranslator as an example, can be extended to others
    translator = GoogleTranslator(source="auto", target=target_lang)

    while True:
        full_transcription = transcription_q.get()
        if full_transcription is None:
            time.sleep(0.1)
            continue

        translated_text = translator.translate(text=full_transcription)

        update_ui_callback(translated_text)
        translation_q.put(translated_text)
        transcription_q.task_done()
