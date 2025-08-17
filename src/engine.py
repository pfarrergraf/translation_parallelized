import queue
import threading
import torch
import time
import logging
import socket

from src.config import *
from src.vad_processor import VADProcessor
from faster_whisper import WhisperModel
from elevenlabs.client import ElevenLabs

# Corrected import to use the correct function name from audio_handler
from src.audio_handler import audio_stream_vad, get_input_devices
from src.transcription_service import transcribe_audio_ui
from src.translation_service import translate_text_ui as deepl_translate_text_ui
from src.google_translator_service import translate_text_ui_google_translator, get_google_supported_languages
from src.mymemory_translator_service import translate_text_ui_mymemory_translator, get_mymemory_supported_languages
from src.tts_service import TTSService


class TranslationEngine:
    def __init__(self, status_update_callback):
        self.status_update_callback = status_update_callback
        self.is_running = False
        self.stream, self.threads, self.queues = None, [], {}
        self.status_update_callback("status", "Initializing models...")
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        # Set preferred compute_type, fallback logic will be in start()
        if self.device == "cuda":
            self.compute_type = "float16"
        else:
            self.compute_type = "float32"
        self.whisper_model = None
        self.elevenlabs_client = None
        if ELEVENLABS_API_KEY:
            try:
                self.elevenlabs_client = ElevenLabs(api_key=ELEVENLABS_API_KEY)
                self.status_update_callback("status", "ElevenLabs client initialized.")
            except Exception as e:
                self.status_update_callback(
                    "error", f"Error initializing ElevenLabs client: {e}. TTS will be unavailable."
                )
        else:
            self.status_update_callback("status", "ElevenLabs API key not found. TTS will be unavailable.")

        self.status_update_callback("status", "Models loaded.")

        self._initialize_languages()

    # _initialize_languages method remains the same
    def _initialize_languages(self):
        self.languages_source_deepl = {"English": "en", "German": "de"}
        self.languages_target_deepl = {"English": "EN-US", "German": "DE", "Russian": "RU", "French": "FR"}
        self.languages_source_google = get_google_supported_languages("source")
        self.languages_target_google = get_google_supported_languages("target")
        self.languages_source_mymemory = get_mymemory_supported_languages("source")
        self.languages_target_mymemory = get_mymemory_supported_languages("target")

        self.unified_source_languages = {}
        self.unified_target_languages = {}
        self.language_map = {"source": {}, "target": {}}

        # DeepL
        for lang_name, code in self.languages_source_deepl.items():
            if lang_name not in self.unified_source_languages:
                self.unified_source_languages[lang_name] = code
            if code not in self.language_map["source"]:
                self.language_map["source"][code] = {}
            self.language_map["source"][code]["deepl"] = code

        for lang_name, code in self.languages_target_deepl.items():
            if lang_name not in self.unified_target_languages:
                self.unified_target_languages[lang_name] = code
            if code not in self.language_map["target"]:
                self.language_map["target"][code] = {}
            self.language_map["target"][code]["deepl"] = code

        # Google
        for lang_name, code in self.languages_source_google.items():
            if lang_name not in self.unified_source_languages:
                self.unified_source_languages[lang_name] = code
            if code not in self.language_map["source"]:
                self.language_map["source"][code] = {}
            self.language_map["source"][code]["google"] = code

        for lang_name, code in self.languages_target_google.items():
            if lang_name not in self.unified_target_languages:
                self.unified_target_languages[lang_name] = code
            if code not in self.language_map["target"]:
                self.language_map["target"][code] = {}
            self.language_map["target"][code]["google"] = code

        # MyMemory
        for lang_name, code in self.languages_source_mymemory.items():
            if lang_name not in self.unified_source_languages:
                self.unified_source_languages[lang_name] = code
            if code not in self.language_map["source"]:
                self.language_map["source"][code] = {}
            self.language_map["source"][code]["mymemory"] = code

        for lang_name, code in self.languages_target_mymemory.items():
            if lang_name not in self.unified_target_languages:
                self.unified_target_languages[lang_name] = code
            if code not in self.language_map["target"]:
                self.language_map["target"][code] = {}
            self.language_map["target"][code]["mymemory"] = code

    def _ui_callback(self, event_type, lang=""):
        return lambda text: self.status_update_callback(event_type, {"lang": lang, "text": text})

    def _audio_level_callback(self, level):
        self.status_update_callback("audio_level", level)

    def start(self, config, audio_stream_queue=None):
        if self.is_running:
            return
        self.is_running = True
        self.status_update_callback("status", "Engine Starting...")

        model_size = config.get("model_size", "base")
        blocksize = config.get("blocksize", 512)
        input_device_id = config.get("input_device_id")

        models_path = {
            "base": "models/whisper_models/models--Systran--faster-whisper-base",
            "medium": "models/whisper_models/models--Systran--faster-whisper-medium",
            "large-v2": "models/whisper_models/models--Systran--faster-whisper-large-v2",
        }

        # Fallback routine for compute_type and device
        whisper_loaded = False
        error_msgs = []
        if self.device == "cuda":
            compute_types = ["float16", "float32", "int8"]
            print("CUDA found. Trying compute types in order: float16, float32, int8.")
            for ctype in compute_types:
                try:
                    print(f"Trying CUDA with compute_type={ctype}...")
                    self.status_update_callback("status", f"Loading Whisper model: {model_size} (CUDA, {ctype})")
                    self.whisper_model = WhisperModel(
                        models_path[model_size],
                        device="cuda",
                        compute_type=ctype,
                    )
                    print(f"Loaded Whisper model with CUDA and compute_type={ctype}.")
                    self.status_update_callback("status", f"Whisper model loaded (CUDA, {ctype}).")
                    whisper_loaded = True
                    break
                except Exception as e:
                    msg = f"Failed to load Whisper model with CUDA and compute_type={ctype}: {e}"
                    print(msg)
                    error_msgs.append(msg)
            if not whisper_loaded:
                print("All CUDA compute types failed. Falling back to CPU.")
                self.status_update_callback("status", "All CUDA compute types failed. Falling back to CPU.")
        if not whisper_loaded:
            cpu_types = ["float32", "int8"]
            for ctype in cpu_types:
                try:
                    print(f"Trying CPU with compute_type={ctype}...")
                    self.status_update_callback("status", f"Loading Whisper model: {model_size} (CPU, {ctype})")
                    self.whisper_model = WhisperModel(
                        models_path[model_size],
                        device="cpu",
                        compute_type=ctype,
                    )
                    print(f"Loaded Whisper model with CPU and compute_type={ctype}.")
                    self.status_update_callback("status", f"Whisper model loaded (CPU, {ctype}).")
                    whisper_loaded = True
                    break
                except Exception as e:
                    msg = f"Failed to load Whisper model with CPU and compute_type={ctype}: {e}"
                    print(msg)
                    error_msgs.append(msg)
        if not whisper_loaded:
            self.status_update_callback("error", "All attempts to load Whisper model failed. See logs for details.")
            for msg in error_msgs:
                print(msg)
            self.stop()
            return

        self.threads = []
        self.queues = {
            "utterance": queue.Queue(),
            "transcription": queue.Queue(),
        }

        # --- Setup Audio Input ---
        self.vad_processor = VADProcessor(
            self.queues["utterance"],
            lambda s: self.status_update_callback("status", f"VAD: {s}"),
            lambda s: self.status_update_callback("error", f"VAD Error: {s}"),
            SAMPLE_RATE,
            POST_SPEECH_SILENCE_DELAY,
        )
        self.threads.append(self.vad_processor)

        self.stream = audio_stream_vad(
            self.vad_processor,
            SAMPLE_RATE,
            blocksize,
            self._audio_level_callback,
            device_id=input_device_id,
        )
        if not self.stream:
            self.status_update_callback("error", "Microphone not found or could not be opened.")
            self.stop()
            return

        # --- Setup Transcription ---
        transcription_thread = threading.Thread(
            target=transcribe_audio_ui,
            args=(
                self.queues["transcription"],
                self.whisper_model,
                config["source_lang"],
                SAMPLE_RATE,
                self.queues["utterance"],
                self._ui_callback("transcription"),
                3,
            ),
            daemon=True,
        )
        self.threads.append(transcription_thread)

        # --- The rest of the start method remains the same ---
        target_languages = [t["lang"] for t in config.get("targets", []) if t.get("lang")]
        transcription_queues_for_translation = []

        for i, target_lang in enumerate(target_languages):
            transcription_q_for_this_lang = queue.Queue()
            transcription_queues_for_translation.append(transcription_q_for_this_lang)
            translation_q_for_tts = queue.Queue()

            translator_service = None
            # Check for DeepL Pro key for specific target languages
            if target_lang in self.languages_target_deepl.values() and DEEPL_AUTH_KEY:
                translator_service = "deepl"
            elif target_lang in self.languages_target_google.values():
                translator_service = "google"
            elif target_lang in self.languages_target_mymemory.values():
                translator_service = "mymemory"
            else:
                logging.warning(
                    f"No specific translator service found for target language: {target_lang}. Defaulting to Google."
                )
                translator_service = "google"

            source_lang_code = (
                self.language_map["source"]
                .get(config["source_lang"], {})
                .get(translator_service, config["source_lang"])
            )
            target_lang_code = self.language_map["target"].get(target_lang, {}).get(translator_service, target_lang)

            translation_thread = None
            if translator_service == "deepl":
                translation_thread = threading.Thread(
                    target=deepl_translate_text_ui,
                    args=(
                        transcription_q_for_this_lang,
                        translation_q_for_tts,
                        DEEPL_AUTH_KEY,
                        source_lang_code,
                        target_lang_code,
                        self._ui_callback("translation", target_lang),
                    ),
                    daemon=True,
                )
            elif translator_service == "google":
                translation_thread = threading.Thread(
                    target=translate_text_ui_google_translator,
                    args=(
                        transcription_q_for_this_lang,
                        translation_q_for_tts,
                        source_lang_code,
                        target_lang_code,
                        self._ui_callback("translation", target_lang),
                    ),
                    daemon=True,
                )
            elif translator_service == "mymemory":
                translation_thread = threading.Thread(
                    target=translate_text_ui_mymemory_translator,
                    args=(
                        transcription_q_for_this_lang,
                        translation_q_for_tts,
                        source_lang_code,
                        target_lang_code,
                        self._ui_callback("translation", target_lang),
                    ),
                    daemon=True,
                )

            if translation_thread:
                self.threads.append(translation_thread)
            else:
                logging.error(f"No valid translator service selected for target language: {target_lang}")
                self.status_update_callback("error", f"No translation for {target_lang} (no valid service).")

            if config.get("enable_tts") and self.elevenlabs_client:
                tts_voice_id = config.get("tts_voice_id", TTS_VOICE_ID)
                tts_model_id = config.get("tts_model_id", TTS_MODEL_ID)
                tts_service = TTSService(self.elevenlabs_client, tts_voice_id, tts_model_id)
                tts_thread = threading.Thread(
                    target=tts_service.start, args=(translation_q_for_tts, audio_stream_queue, i), daemon=True
                )
                self.threads.append(tts_thread)

        def fan_out_transcriptions():
            while self.is_running:
                try:
                    text_to_translate = self.queues["transcription"].get(timeout=0.1)
                    if text_to_translate is None:
                        break
                    for q in transcription_queues_for_translation:
                        q.put(text_to_translate)
                except queue.Empty:
                    time.sleep(0.01)
                    continue
            for q in transcription_queues_for_translation:
                q.put(None)
            logging.info("Transcription fan-out thread stopped.")

        fanout_thread = threading.Thread(target=fan_out_transcriptions, daemon=True)
        self.threads.append(fanout_thread)

        for t in self.threads:
            t.start()
        self.status_update_callback("status", "Translation Active")

    def stop(self):
        if not self.is_running:
            return
        self.status_update_callback("status", "Stopping...")
        self.is_running = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        if hasattr(self, "vad_processor") and self.vad_processor:
            self.vad_processor.stop()

        if "utterance" in self.queues:
            self.queues["utterance"].put(None)
        if "transcription" in self.queues:
            self.queues["transcription"].put(None)

        for t in self.threads:
            if t.is_alive():
                t.join(timeout=2)

        self.threads = []
        self.status_update_callback("status", "Stopped.")