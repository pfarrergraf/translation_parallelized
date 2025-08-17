import numpy as np
import threading
import logging
from elevenlabs import VoiceSettings

log = logging.getLogger(__name__)


class TTSService:
    def __init__(self, client, voice_id, model_id):
        self.client = client
        self.voice_id = voice_id
        self.model_id = model_id

    def fetch_audio_chunks(self, speech_text):
        if not all([speech_text, self.voice_id, self.model_id]):
            log.warning(
                "TTS request skipped due to missing text, voice_id, or model_id."
            )
            return None

        all_chunks = []
        log.info(f"TTS: Requesting audio for text: '{speech_text[:50]}...'")
        try:
            # Construct the request, ensuring IDs are valid
            request_args = {
                "text": speech_text,
                "voice_id": self.voice_id,
                "model_id": self.model_id,
                "output_format": "pcm_22050",
                "voice_settings": VoiceSettings(
                    stability=0.0,
                    similarity_boost=1.0,
                    style=0.0,
                    use_speaker_boost=True,
                ),
            }
            audio_stream_chunks = self.client.text_to_speech.stream(**request_args)

            for chunk in audio_stream_chunks:
                if chunk:
                    all_chunks.append(chunk)

            if not all_chunks:
                log.warning(f"TTS: No audio data received for '{speech_text[:50]}...'")
                return None

            log.info(f"TTS: Successfully received audio for '{speech_text[:50]}...'")
            return b"".join(all_chunks)  # Return a single bytes object

        except Exception as e:
            log.error(f"TTS Error for '{speech_text[:50]}...': {e}", exc_info=False)
            return None  # Return None on error

    def start(self, translation_q, final_audio_q, channel_index):
        """
        Processes text from a translation queue, fetches TTS audio,
        and puts the result into the final, ordered audio queue.
        """
        while True:
            translated_text = translation_q.get()
            if translated_text is None:
                log.info(f"TTS process for channel {channel_index} received stop signal.")
                # Don't propagate stop signal here, let the engine handle it
                break

            audio_data = self.fetch_audio_chunks(translated_text)

            if audio_data:
                # Put the result into the shared queue with its channel index
                final_audio_q.put((channel_index, audio_data))
