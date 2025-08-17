import deepl
import time


def translate_text_ui(
    transcription_q,
    translation_q,
    deepl_auth_key,
    source_lang,
    target_lang,
    update_ui_callback,
):
    translator = deepl.Translator(deepl_auth_key)
    while True:
        full_transcription = transcription_q.get()
        if full_transcription is None:
            # litle break
            time.sleep(0.1)
            continue

        translation = translator.translate_text(
            full_transcription,
            source_lang=source_lang,
            target_lang=target_lang,
        )
        translated_text = translation.text.strip()

        update_ui_callback(translated_text)
        translation_q.put(translated_text)
        transcription_q.task_done()
