document.addEventListener('DOMContentLoaded', () => {

    const elements = {
        modelSize: document.getElementById('model-size'),
        blockSize: document.getElementById('blocksize'),
        ttsVoiceId: document.getElementById('tts-voice-id'),
        ttsModelId: document.getElementById('tts-model-id'),
        saveBtn: document.getElementById('save-settings-btn'),
        elevenlabsNotice: document.getElementById('elevenlabs-notice'),
        form: document.getElementById('settings-form'),
    };

    // These values are passed from Python in settings.html, but we have a fallback here.
    const TTS_VOICES = window.TTS_VOICES || {
        "MALE": { "Ben": "Im2Ohyl69T6AzstyhhQJ", "Declan Sage": "kqVT88a5QfII1HNAEPTJ", "Marc": "UgBBYS2sOqTuMpoF3BR0" },
        "FEMALE": { "Emillia": "Dt2jDzhoZC0pZw5bmy2S", "Jessica": "g6xIsTj2HwM6VR4iXFCw" }
    };
    const TTS_MODELS = window.TTS_MODELS || [
        "eleven_multilingual_v2", "eleven_turbo_v2.5", "eleven_multilingual_sts_v2", "eleven_english_sts_v2"
    ];

    function populateSelect(selectElement, data) {
        selectElement.innerHTML = '';
        if (Array.isArray(data)) {
            data.forEach(item => selectElement.add(new Option(item, item)));
        } else { // Is an object with groups
            for (const groupName in data) {
                const optgroup = document.createElement('optgroup');
                optgroup.label = groupName;
                for (const optionName in data[groupName]) {
                    optgroup.appendChild(new Option(optionName, data[groupName][optionName]));
                }
                selectElement.appendChild(optgroup);
            }
        }
    }

    async function fetchAndApplySettings() {
        try {
            // Corrected to fetch from the config endpoint
            const response = await fetch('/api/config');
            if (!response.ok) throw new Error(`HTTP Error: ${response.status}`);
            
            const settings = await response.json();
            
            // Apply loaded settings to form fields
            elements.modelSize.value = settings.model_size || 'base';
            elements.blockSize.value = settings.blocksize || 512;
            
            // Handle TTS settings based on API key availability
            if (settings.elevenlabs_available) {
                elements.ttsVoiceId.disabled = false;
                elements.ttsModelId.disabled = false;
                elements.elevenlabsNotice.classList.add('hidden');
                
                populateSelect(elements.ttsVoiceId, TTS_VOICES);
                populateSelect(elements.ttsModelId, TTS_MODELS);
                
                elements.ttsVoiceId.value = settings.tts_voice_id || 'Im2Ohyl69T6AzstyhhQJ';
                elements.ttsModelId.value = settings.tts_model_id || 'eleven_multilingual_v2';
            } else {
                elements.ttsVoiceId.disabled = true;
                elements.ttsModelId.disabled = true;
                elements.ttsVoiceId.innerHTML = '<option>Unavailable</option>';
                elements.ttsModelId.innerHTML = '<option>Unavailable</option>';
                elements.elevenlabsNotice.classList.remove('hidden');
            }

        } catch (error) {
            console.error('Error fetching settings:', error);
            alert('Could not load application settings. Please try again.');
        }
    }

    async function saveSettings(event) {
        event.preventDefault(); // Prevent default form submission
        
        const originalText = elements.saveBtn.textContent;
        elements.saveBtn.textContent = 'Saving...';
        elements.saveBtn.disabled = true;

        const settingsToSave = {
            model_size: elements.modelSize.value,
            blocksize: parseInt(elements.blockSize.value, 10),
            tts_voice_id: elements.ttsVoiceId.value,
            tts_model_id: elements.ttsModelId.value,
        };

        try {
            const response = await fetch('/api/settings', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(settingsToSave),
            });

            if (response.ok) {
                elements.saveBtn.textContent = 'Saved!';
                setTimeout(() => {
                    window.location.href = '/dashboard';
                }, 1000); // Redirect after a short delay
            } else {
                const errorData = await response.json();
                throw new Error(errorData.message || 'Failed to save settings.');
            }
        } catch (error) {
            console.error('Error saving settings:', error);
            alert(`Error: ${error.message}`);
            elements.saveBtn.textContent = originalText;
            elements.saveBtn.disabled = false;
        }
    }

    // Initial Load
    fetchAndApplySettings();
    elements.form.addEventListener('submit', saveSettings);
});