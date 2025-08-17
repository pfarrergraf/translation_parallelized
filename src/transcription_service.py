import torch
import time
import queue
import numpy as np


def transcribe_audio_ui(
    transcription_q,
    model,
    source_lang,
    sample_rate,
    utterance_q,
    update_ui_callback,
    batch_size=3,  # New parameter for batch size
):
    while True:
        collected_audio_chunks = []

        # Collect available utterances up to batch_size with a timeout
        while len(collected_audio_chunks) < batch_size:
            try:
                # Use a blocking get with a timeout to reduce busy-waiting
                audio_data = utterance_q.get(timeout=0.1)
                if audio_data is None:
                    # Signal to stop or handle end of stream
                    utterance_q.task_done()  # Mark the None as done
                    break  # Stop collecting if None is received

                collected_audio_chunks.append(audio_data)
            except queue.Empty:
                # No more items in queue within the timeout, process what we have
                break

        if not collected_audio_chunks:  # If no data was collected, continue to next iteration
            time.sleep(0.01)  # Small sleep to prevent busy-waiting if queues are consistently empty
            continue

        # Concatenate the collected audio chunks into a single NumPy array
        combined_audio_data = np.concatenate(collected_audio_chunks)

        with torch.no_grad():
            segments, info = model.transcribe(combined_audio_data, beam_size=2, task="transcribe", language=source_lang)

        full_transcription = ""
        for segment in segments:
            full_transcription += segment.text + " "

        full_transcription = full_transcription.strip()
        if full_transcription:
            update_ui_callback(full_transcription)
            transcription_q.put(full_transcription)

        # Mark all processed utterances as done
        for _ in collected_audio_chunks:
            utterance_q.task_done()
