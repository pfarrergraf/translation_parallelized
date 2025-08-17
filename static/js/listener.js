document.addEventListener('DOMContentLoaded', () => {   
    // These variables are set by the Jinja2 template in a <script> tag
    if (typeof hostname === 'undefined' || typeof selectedLangIndex === 'undefined') {
        console.error("Configuration variables (hostname, selectedLangIndex) are not defined.");
        setStatus("Configuration Error. Cannot start stream.", 'error');
        return;
    }

    const elements = {
        startView: document.getElementById('start-view'),
        playerView: document.getElementById('player-view'),
        startListeningBtn: document.getElementById('start-listening-btn'),
        audioPlayer: document.getElementById('audio-player'),
        statusBanner: document.getElementById('status-banner'),
        statusMessage: document.getElementById('status-message'),
        liveIndicator: document.getElementById('live-indicator'),
        playerIcon: document.getElementById('player-icon'),
        fallbackMessage: document.getElementById('fallback-message')
    };
    
    const audioQueue = [];
    let isPlaying = false;
    let audioSequenceIndex = 0; // Internal index for queuing

    function setStatus(text, type = 'info') {
        if (!elements.statusBanner || !elements.statusMessage) return;
        elements.statusMessage.textContent = text;
        
        elements.statusBanner.classList.remove('bg-yellow-500', 'text-yellow-900', 'bg-red-500', 'text-red-100', 'bg-sky-500', 'text-sky-100');
        let classes = '';
        if (type === 'error') classes = 'bg-red-500 text-red-100';
        else if (type === 'success') classes = 'bg-sky-500 text-sky-100';
        else classes = 'bg-yellow-500 text-yellow-900';

        elements.statusBanner.className = `text-center py-2 font-semibold ${classes}`;
        elements.statusBanner.classList.remove('hidden');
    }

    function setPlayingState(playing) {
        if(playing) {
            elements.liveIndicator.classList.add('animate-pulse-live', 'pulse-ring');
            elements.playerIcon.classList.add('text-sky-400');
            elements.playerIcon.classList.remove('text-slate-500');
        } else {
            elements.liveIndicator.classList.remove('animate-pulse-live', 'pulse-ring');
            elements.playerIcon.classList.remove('text-sky-400');
            elements.playerIcon.classList.add('text-slate-500');
        }
    }

    function base64ToArrayBuffer(base64) {
        const binaryString = window.atob(base64);
        const len = binaryString.length;
        const bytes = new Uint8Array(len);
        for (let i = 0; i < len; i++) {
            bytes[i] = binaryString.charCodeAt(i);
        }
        return bytes.buffer;
    }

    // Creates a valid WAV file in memory to be played by the <audio> element.
    function createWavBlob(pcmData) {
        const sampleRate = 22050; // Must match output_format in tts_service.py
        const numChannels = 1;
        const bytesPerSample = 2; // 16-bit PCM
        const blockAlign = numChannels * bytesPerSample;
        const byteRate = sampleRate * blockAlign;
        const dataSize = pcmData.byteLength;
        const buffer = new ArrayBuffer(44 + dataSize);
        const view = new DataView(buffer);

        // RIFF header
        view.setUint32(0, 0x52494646, false); // "RIFF"
        view.setUint32(4, 36 + dataSize, true);
        view.setUint32(8, 0x57415645, false); // "WAVE"
        // "fmt " sub-chunk
        view.setUint32(12, 0x666d7420, false); // "fmt "
        view.setUint32(16, 16, true); // Sub-chunk size
        view.setUint16(20, 1, true); // Audio format (1 for PCM)
        view.setUint16(22, numChannels, true);
        view.setUint32(24, sampleRate, true);
        view.setUint32(28, byteRate, true);
        view.setUint16(32, blockAlign, true);
        view.setUint16(34, bytesPerSample * 8, true); // Bits per sample
        // "data" sub-chunk
        view.setUint32(36, 0x64617461, false); // "data"
        view.setUint32(40, dataSize, true);

        new Uint8Array(buffer, 44).set(new Uint8Array(pcmData));

        return new Blob([view], { type: 'audio/wav' });
    }

    function playNextInQueue() {
        if (isPlaying || audioQueue.length === 0) {
            return;
        }
        
        const audioClip = audioQueue.shift(); // Get the next clip
        isPlaying = true;
        setPlayingState(true);

        const audioBlob = createWavBlob(audioClip.data);
        const audioUrl = URL.createObjectURL(audioBlob);
        
        elements.audioPlayer.src = audioUrl;
        elements.audioPlayer.play().catch(e => {
            console.error("Audio playback failed:", e);
            setStatus("Playback error. Please tap the screen.", "error");
            isPlaying = false;
            setPlayingState(false);
        });
    }

    elements.audioPlayer.onended = () => {
        isPlaying = false;
        setPlayingState(false);
        URL.revokeObjectURL(elements.audioPlayer.src);
        playNextInQueue();
    };

    function connectWebSocket() {
        const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${wsProtocol}//${hostname}/ws/audio`;
        
        setStatus("Connecting to audio stream...", 'info');
        const ws = new WebSocket(wsUrl);

        ws.onopen = () => {
            setStatus("Connection established. Waiting for audio...", 'success');
            setTimeout(() => elements.fallbackMessage.classList.remove('hidden'), 5000);
        };

        ws.onmessage = (event) => {
            const message = JSON.parse(event.data);
            if (message.type === 'audio_chunk') {
                // The 'index' from the server is the language channel index.
                // We only process the chunk if it's for our selected language.
                if (message.data.index === selectedLangIndex) {
                    elements.fallbackMessage.classList.add('hidden');
                    const audioData = base64ToArrayBuffer(message.data.audio);
                    audioQueue.push({ index: audioSequenceIndex++, data: audioData });
                    playNextInQueue();
                }
            }
        };

        ws.onclose = (event) => {
            setPlayingState(false);
            if (event.wasClean) {
                setStatus("Stream finished.", 'info');
            } else {
                setStatus("Connection lost. Reconnecting in 5s...", 'error');
                setTimeout(connectWebSocket, 5000);
            }
        };

        ws.onerror = (error) => {
            console.error("WebSocket Error:", error);
            setStatus("Connection error.", 'error');
            setPlayingState(false);
        };
    }

    // Initial setup: Wait for user to click the start button.
    elements.startListeningBtn.addEventListener('click', () => {
        // Switch views
        elements.startView.classList.add('hidden');
        elements.playerView.classList.remove('hidden');

        // Because this function is called directly from a user click,
        // we can now safely start audio playback.
        elements.audioPlayer.play().catch(()=>{
            // This initial play might be on an empty source, but it "unlocks" the audio element.
        });

        // Start the WebSocket connection
        connectWebSocket();
    }, { once: true }); // Only allow this to be clicked once.
});