import numpy as np
import time
import queue
import threading
import torch
from silero_vad import load_silero_vad


class VADProcessor(threading.Thread):
    def __init__(
        self,
        utterance_queue,
        status_callback,
        error_callback,
        sample_rate,
        post_speech_silence_delay,
    ):
        super().__init__()
        self.audio_chunks_queue = queue.Queue()
        self.stop_event = threading.Event()
        self.vad_model = None
        self.vad_device = "cuda" if torch.cuda.is_available() else "cpu"

        self.utterance_queue = utterance_queue
        self.status_callback = status_callback
        self.error_callback = error_callback
        self.sample_rate = sample_rate
        self.post_speech_silence_delay = post_speech_silence_delay

    def custom_load_silero_vad(self, onnx=False):
        def init_jit_model(model_path: str, device):
            model = torch.jit.load(model_path, map_location=device)
            model.eval()
            model = model.to(device)
            return model

        from silero_vad.utils_vad import OnnxWrapper

        torch.set_num_threads(2)

        print("Loading Silero VAD model...")
        model_name = "silero_vad.onnx" if onnx else "silero_vad.jit"
        model_file_path = f"models/{model_name}"  # Adjusted path for local model loading

        if onnx:
            model = OnnxWrapper(model_file_path, force_onnx_cpu=True)
        else:
            device = torch.device(self.vad_device)
            model = init_jit_model(model_file_path, device)
        return model

    def add_chunk(self, chunk):
        self.audio_chunks_queue.put(chunk)

    def run(self):
        self.status_callback("Loading Silero VAD model...")
        try:
            self.vad_model = self.custom_load_silero_vad()
            print(f"Silero VAD model loaded on device: {self.vad_device}")
            self.status_callback(f"Silero VAD model loaded on {self.vad_device}.")
        except Exception as e:
            self.error_callback(f"Error loading Silero VAD model: {e}. Check internet or torch/torchaudio.")
            self.stop_event.set()
            return

        current_utterance_buffer = np.array([], dtype=np.float32)
        is_speaking = False
        last_speech_time = 0.0

        self.status_callback("VAD processor started, waiting for speech...")

        while not self.stop_event.is_set():
            try:
                chunk = self.audio_chunks_queue.get(timeout=0.1)

                try:
                    audio_tensor = torch.from_numpy(chunk.flatten()).to(self.vad_device)
                except Exception as e:
                    self.error_callback(f"Error converting audio chunk to tensor: {e}")
                    self.stop_event.set()
                    break  # Exit the loop on critical error

                try:
                    speech_prob = self.vad_model(audio_tensor, self.sample_rate).item()
                except Exception as e:
                    self.error_callback(f"Error during VAD model inference: {e}")
                    self.stop_event.set()
                    break  # Exit the loop on critical error

                speech_detected_this_chunk = speech_prob > 0.5
                current_time = time.time()

                if speech_detected_this_chunk:
                    last_speech_time = current_time
                    if not is_speaking:
                        self.status_callback("(Speech detected - recording utterance...)")
                        is_speaking = True
                    current_utterance_buffer = np.concatenate((current_utterance_buffer, chunk.flatten()))
                else:
                    if is_speaking:
                        current_utterance_buffer = np.concatenate((current_utterance_buffer, chunk.flatten()))
                        if (current_time - last_speech_time) > self.post_speech_silence_delay:
                            self.status_callback("(Silence too long - processing utterance...)")
                            is_speaking = False
                            if len(current_utterance_buffer) > 0:
                                self.utterance_queue.put(current_utterance_buffer)
                                self.status_callback("Transcribing...")
                            current_utterance_buffer = np.array([], dtype=np.float32)
                    else:
                        current_utterance_buffer = np.array([], dtype=np.float32)

                time.sleep(0.005)

            except queue.Empty:
                current_time = time.time()
                if is_speaking and (current_time - last_speech_time) > self.post_speech_silence_delay:
                    self.status_callback("(Silence too long - processing utterance from empty queue...)")
                    is_speaking = False
                    if len(current_utterance_buffer) > 0:
                        self.utterance_queue.put(current_utterance_buffer)
                        self.status_callback("Transcribing...")
                    current_utterance_buffer = np.array([], dtype=np.float32)
                continue
            except Exception as e:
                self.error_callback(f"Unhandled error in VAD processing loop: {e}")
                self.stop_event.set()
                break

        if not self.stop_event.is_set():  # Only emit if not stopped by an error
            self.status_callback("VAD processor thread stopped.")

    def stop(self):
        self.stop_event.set()
