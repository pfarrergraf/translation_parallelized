# Real-time Audio Translation and Broadcasting Application

This application provides real-time audio translation and broadcasting capabilities, allowing users to listen to live audio events translated into multiple target languages. It leverages various AI/ML models for speech-to-text (STT), machine translation (MT), and text-to-speech (TTS) to deliver a seamless multilingual experience.

## Features

*   **Real-time Audio Transcription:** Transcribes live audio input into text.
*   **Multi-language Translation:** Supports translation of transcribed text into multiple target languages using various translation services (Google, DeepL, MyMemory).
*   **Live Audio Broadcasting:** Broadcasts translated audio streams to connected listeners via WebSockets.
*   **Web-based Interface:** Provides a user-friendly web interface for managing translation sessions, selecting languages, and listening to translated audio.
*   **Configurable Translator Services:** Allows selection of preferred translation service. (Note: Translation and Text-to-Speech features require active internet connection and valid API keys.)
*   **Dynamic Listener URLs:** Generates unique URLs for listeners to access specific translated audio channels.

## Technologies Used

The application is built primarily with Python and utilizes the following key libraries and frameworks:

*   **Backend:**
    *   [`aiohttp`](https://docs.aiohttp.org/en/stable/): Asynchronous HTTP client/server framework for Python.
    *   [`aiohttp-jinja2`](https://aiohttp-jinja2.readthedocs.io/en/stable/): Jinja2 template rendering for aiohttp.
    *   [`aiortc`](https://aiortc.readthedocs.io/en/latest/): WebRTC for Python, used for real-time communication.
    *   [`torch`](https://pytorch.org/): PyTorch for deep learning models.
    *   [`torchaudio`](https://pytorch.org/audio/stable/): PyTorch's audio domain library.
    *   [`numpy`](https://numpy.org/): Fundamental package for numerical computing.
    *   [`faster-whisper`](https://github.com/guillaumekln/faster-whisper): Fast and efficient Whisper transcription.
    *   [`ctranslate2`](https://opennmt.net/CTranslate2/): Fast inference engine for OpenNMT models.
    *   [`silero_vad`](https://github.com/snakers4/silero-vad): Voice Activity Detection.
    *   [`soundfile`](https://pysoundfile.readthedocs.io/en/latest/): Reading and writing sound files.
    *   [`sounddevice`](https://python-sounddevice.readthedocs.io/en/0.4.6/): Play and record sound.
    *   [`elevenlabs`](https://docs.elevenlabs.io/): Text-to-Speech service integration.
    *   [`deepl`](https://pypi.org/project/deepl/): DeepL API client for translation.
    *   [`deep-translator`](https://pypi.org/project/deep-translator/): A flexible Python library for various translation services (likely used for Google/MyMemory).
    *   [`python-dotenv`](https://pypi.org/project/python-dotenv/): Loading environment variables from `.env` files.

*   **Frontend:**
    *   HTML, CSS, JavaScript
    *   WebSockets for real-time communication.

## Setup and Installation

To set up and run the application locally, follow these steps:

1.  **Clone the repository:**

    ```bash
    git clone https://github.com/KCOFODILE/auto_translation.git
    cd your-repo-name
    ```

2.  **Create a virtual environment (recommended):**

    ```bash
    python -m venv venv
    # On Windows
    .\venv\Scripts\activate
    # On macOS/Linux
    source venv/bin/activate
    ```

3.  **Install dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

4.  **Environment Variables:**
    Create a `.env` file in the root directory of the project and add your API keys. These are optional and only required if you intend to use the online translation and Text-to-Speech features.

    ```
    # Optional Service Keys (for online translation and TTS)
    ELEVENLABS_API_KEY=your_elevenlabs_api_key
    DEEPL_AUTH_KEY=your_deepl_api_key
    # GOOGLE_TRANSLATE_API_KEY is not directly used by deep-translator, but can be kept for reference if needed
    # MYMEMORY_API_KEY is not directly used by deep-translator, but can be kept for reference if needed
    ```
    (Note: The application will run for local transcription without these keys. Translation and TTS features will be disabled if keys are not provided or invalid.)

## Running the Application

To start the application, run the `main.py` file:

```bash
python main.py
```
The application will be accessible on your local network at `http://<your_local_ip>:5000`.