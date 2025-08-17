import sounddevice as sd
import numpy as np
import threading


# Buffer for direct audio chunks
direct_audio_buffer = np.array([], dtype="float32")
buffer_lock = threading.Lock()


def get_input_devices():
    """Returns a list of available audio input devices."""
    devices = sd.query_devices()
    input_devices = []
    for i, device in enumerate(devices):
        if device["max_input_channels"] > 0:
            # Include host API info for better identification
            host_api = sd.query_hostapis(device["hostapi"])
            input_devices.append({"name": device["name"], "id": i, "host_api": host_api["name"]})
    return input_devices


def audio_stream_vad(vad_processor_instance, sample_rate, blocksize, audio_level_callback, device_id=None):
    """
    Starts an audio stream that feeds a VAD processor and reports audio levels.
    """
    # Explicitly find the device by ID to ensure unambiguous selection
    selected_device_info = None
    if device_id is not None:
        try:
            # Query all devices and find the one matching the ID
            all_devices = sd.query_devices()
            for i, dev in enumerate(all_devices):
                if i == int(device_id):  # Ensure device_id is treated as int
                    selected_device_info = dev
                    break
        except Exception as e:
            print(f"Error querying device with ID {device_id}: {e}")
            selected_device_info = None  # Fallback to default behavior if query fails

    if selected_device_info is None:
        print(f"Warning: Device ID {device_id} not found or invalid. Attempting to use default input device.")
        # If device_id is not found or None, let sounddevice pick the default
        # This might still lead to the original error if the default is ambiguous by name
        device_to_use = None
    else:
        device_to_use = selected_device_info["index"]  # Use the integer index

    try:
        stream = sd.InputStream(
            samplerate=sample_rate,
            blocksize=blocksize,
            dtype="float32",
            device=device_to_use,  # Use the explicitly found device index
            channels=1,
            callback=lambda indata, frames, time_info, status: audio_callback_vad(
                indata, frames, time_info, status, vad_processor_instance, audio_level_callback
            ),
        )
        stream.start()
        return stream
    except sd.PortAudioError as e:
        print(f"Error initializing audio device: {e}. Please ensure your microphone is connected and working.")
        return None
    except Exception as e:
        print(f"An unexpected error occurred during audio recording: {e}")
        return None


def audio_callback_vad(indata, frames, time_info, status, vad_processor_instance, audio_level_callback):
    """Callback for the VAD audio stream."""
    if status:
        print(f"[Warning] {status}")

    vad_processor_instance.add_chunk(indata.copy())

    # Calculate RMS level and call the callback function directly
    rms = np.sqrt(np.mean(indata**2))
    # Normalize RMS to a 0-1 range for the UI meter.
    # A multiplier makes the meter more responsive to typical speech levels.
    normalized_rms = min(rms * 15.0, 1.0)

    # Call the function that was passed in to update the UI.
    audio_level_callback(float(normalized_rms))


def audio_stream_direct(
    utterance_q, sample_rate, blocksize, chunk_duration_seconds, audio_level_callback, device_id=None
):
    """
    Starts an audio stream that chunks audio by a fixed duration.
    """
    print(f"\nStarting direct audio recording ({chunk_duration_seconds}s chunks).")

    # Explicitly find the device by ID to ensure unambiguous selection
    selected_device_info = None
    if device_id is not None:
        try:
            all_devices = sd.query_devices()
            for i, dev in enumerate(all_devices):
                if i == int(device_id):  # Ensure device_id is treated as int
                    selected_device_info = dev
                    break
        except Exception as e:
            print(f"Error querying device with ID {device_id}: {e}")
            selected_device_info = None

    if selected_device_info is None:
        print(f"Warning: Device ID {device_id} not found or invalid. Attempting to use default input device.")
        device_to_use = None
    else:
        device_to_use = selected_device_info["index"]

    frames_per_chunk = int(sample_rate * chunk_duration_seconds)

    try:
        stream = sd.InputStream(
            samplerate=sample_rate,
            blocksize=blocksize,
            dtype="float32",
            device=device_to_use,  # Use the explicitly found device index
            channels=1,
            callback=lambda indata, frames, time_info, status: audio_callback_direct(
                indata, frames, time_info, status, utterance_q, frames_per_chunk, audio_level_callback
            ),
        )
        stream.start()
        return stream
    except sd.PortAudioError as e:
        print(f"Error initializing audio device: {e}. Please ensure your microphone is connected and working.")
        return None
    except Exception as e:
        print(f"An unexpected error occurred during audio recording: {e}")
        return None


def audio_callback_direct(indata, frames, time_info, status, utterance_q, frames_per_chunk, audio_level_callback):
    """Callback for the direct chunking audio stream."""
    global direct_audio_buffer
    if status:
        print(f"[Warning] {status}")

    # Calculate RMS level and call the callback function directly
    rms = np.sqrt(np.mean(indata**2))
    normalized_rms = min(rms * 15.0, 1.0)

    # Call the function directly.
    audio_level_callback(float(normalized_rms))

    with buffer_lock:
        direct_audio_buffer = np.append(direct_audio_buffer, indata.copy())

        while len(direct_audio_buffer) >= frames_per_chunk:
            chunk = direct_audio_buffer[:frames_per_chunk]
            direct_audio_buffer = direct_audio_buffer[frames_per_chunk:]
            utterance_q.put(chunk)