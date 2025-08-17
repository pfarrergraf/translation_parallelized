// Note: This script assumes localization.js is loaded as a module.
// It also requires the QR Code modal HTML and the qrcode.min.js library.

document.addEventListener('DOMContentLoaded', () => {
    const wsProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${wsProtocol}//${window.location.host}/ws/status`;
    let ws;
    let configData = {};
    let targetLanguageOptions = [];
    let browserAudioDevices = [];
    let audioMeterResources = { stream: null, context: null, source: null, analyser: null };


    const elements = {
        startStopButton: document.getElementById('start-stop-button'),
        saveChangesButton: document.getElementById('save-changes-button'),
        settingsLink: document.getElementById('settings-link'), // Added for disabling
        audioInput: document.getElementById('audio-input'),
        inputLanguage: document.getElementById('input-language'),
        addChannelBtn: document.getElementById('add-channel-btn'),
        channelsList: document.getElementById('output-channels-list'),
        channelTemplate: document.getElementById('ai-channel-template'),
        conferenceName: document.getElementById('conference-name'),
        listenerLink: document.getElementById('listener-link'),
        copyLinkBtn: document.getElementById('copy-link-btn'),
        generateQrBtn: document.getElementById('generate-qr-btn'),
        audioMeter: document.getElementById('audio-meter'),
        transcriptionContainer: document.getElementById('transcription-container'),
        statusLog: document.getElementById('status-log'),
        // Status Indicators
        statusMic: document.getElementById('status-mic'),
        statusInputLang: document.getElementById('status-input-lang'),
        statusOutputLang: document.getElementById('status-output-lang'),
        statusTranslation: document.getElementById('status-translation'),
        // QR Code Modal
        qrCodeModal: document.getElementById('qr-code-modal'),
        qrCodeContainer: document.getElementById('qr-code-container'),
        qrCodeLink: document.getElementById('qr-code-link'),
        qrCodeCloseBtn: document.getElementById('qr-modal-close'),
    };

    function setupWebSocket() {
        ws = new WebSocket(wsUrl);
        ws.onopen = () => logStatus('WebSocket connected.');
        ws.onmessage = handleWebSocketMessage;
        ws.onclose = () => {
            logStatus('WebSocket disconnected. Reconnecting...');
            setTimeout(setupWebSocket, 3000);
        };
        ws.onerror = (error) => logStatus(`WebSocket error: ${error.message}`, 'error');
    }

    function handleWebSocketMessage(event) {
        const message = JSON.parse(event.data);
        switch(message.type) {
            case 'conference_update':
                // The listener link is now pre-filled, but we can update if the name changes
                elements.listenerLink.value = message.data.url;
                elements.conferenceName.value = message.data.name;
                break;
            case 'status':
                logStatus(message.data);
                break;
            case 'transcription':
                elements.transcriptionContainer.textContent = message.data.text;
                break;
            case 'error':
                 logStatus(`ERROR: ${message.data}`, 'error');
                 break;
            case 'audio_level':
                 // This will only be active when translation is running, but we keep the client-side one for pre-flight checks
                 if(document.body.dataset.isRunning === 'true') {
                    const volume = Math.min(100, message.data * 100);
                    if(elements.audioMeter) {
                        elements.audioMeter.style.width = `${volume}%`;
                    }
                 }
                break;
        }
    }
    
    function updateStatus(element, isOk, okText, errorText) {
        if (!element) return;
        const icon = element.querySelector('svg');
        const text = element.querySelector('span');
        
        if (isOk) {
            icon.classList.remove('text-slate-500', 'text-red-500');
            icon.classList.add('text-green-500');
            text.textContent = okText;
        } else {
            icon.classList.remove('text-slate-500', 'text-green-500');
            icon.classList.add('text-red-500');
            text.textContent = errorText;
        }
    }

    function logStatus(message, type = 'info') {
        const p = document.createElement('p');
        p.textContent = `[${new Date().toLocaleTimeString()}] ${message}`;
        if (type === 'error') p.className = 'text-red-400';
        elements.statusLog.appendChild(p);
        elements.statusLog.scrollTop = elements.statusLog.scrollHeight;
    }

    async function requestMicrophonePermission() {
        try {
            // Request permission silently. This will prompt the user if not yet granted.
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            // Get the full device list now that we have permission
            browserAudioDevices = await navigator.mediaDevices.enumerateDevices();
            // Stop the track immediately after getting permission.
            stream.getTracks().forEach(track => track.stop());
            logStatus('Microphone permission granted.');
            return true;
        } catch (err) {
            logStatus(`Microphone permission denied: ${err.message}`, 'error');
            updateStatus(elements.statusMic, false, '', 'Permission denied');
            return false;
        }
    }

    async function fetchConfig() {
        try {
            const hasPermission = await requestMicrophonePermission();
            if (!hasPermission) {
                 elements.audioInput.add(new Option('Microphone access denied', ''));
                 return; // Stop if no permission
            }

            const response = await fetch('/api/config');
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            configData = await response.json();
            
            // Populate Listener Link immediately
            elements.listenerLink.value = configData.listener_url || '...';


            // Populate UI with saved settings
            elements.conferenceName.value = configData.conference_name || 'Live Event';
            populateInputs();
            
            // Restore saved output channels
            elements.channelsList.innerHTML = ''; // Clear any defaults
            if (configData.output_channels && configData.output_channels.length > 0) {
                configData.output_channels.forEach(channel => {
                    const langCode = typeof channel === 'object' ? channel.lang : channel;
                    addAiChannel(langCode);
                });
            } else {
                // If no channels are saved, add one default channel
                addAiChannel(targetLanguageOptions[0]?.[1] || 'en-US');
            }
            
            // Set initial running state based on server status
            if (configData.is_running) {
                setRunningState(true);
            } else {
                setRunningState(false);
            }

            updateUIDependencies();
        } catch (error) {
            logStatus(`Configuration Error: ${error.message}`, 'error');
            updateStatus(elements.statusMic, false, '', 'Could not fetch config');
        }
    }

    function populateInputs() {
        // Audio Devices
        // The backend provides the list for the dropdown
        if (configData.input_devices && configData.input_devices.length > 0) {
            elements.audioInput.innerHTML = '';
            configData.input_devices.forEach(device => {
                const displayName = device.host_api ? `${device.name} (${device.host_api})` : device.name;
                const option = new Option(displayName, device.id);
                elements.audioInput.add(option);
            });
            if (configData.input_device_id) {
                elements.audioInput.value = configData.input_device_id;
            }
            updateStatus(elements.statusMic, true, 'Microphone ready', 'Microphone not available');
            handleAudioDeviceChange(); // Activate meter for the selected device
        } else {
            elements.audioInput.add(new Option('No microphones found', ''));
            updateStatus(elements.statusMic, false, '', 'Microphone not available');
        }

        // Language Dropdowns
        populateDropdown(elements.inputLanguage, configData.languages_source, configData.source_lang);
        targetLanguageOptions = Object.entries(configData.languages_target);
    }
    
    function populateDropdown(selectElement, langObject, selectedValue = null) {
        selectElement.innerHTML = '';
        for (const [name, code] of Object.entries(langObject)) {
            const option = new Option(name, code);
            selectElement.add(option);
        }
        if (selectedValue) {
            selectElement.value = selectedValue;
        }
    }

    async function handleAudioDeviceChange() {
        // Stop any existing stream
        if (audioMeterResources.stream) {
            audioMeterResources.stream.getTracks().forEach(track => track.stop());
        }
        if (audioMeterResources.context && audioMeterResources.context.state !== 'closed') {
            audioMeterResources.context.close();
        }

        const selectedOption = elements.audioInput.options[elements.audioInput.selectedIndex];
        if (!selectedOption) return;

        // Extract the clean name, similar to how it's saved
        const selectedDeviceName = selectedOption.text.split(' (')[0];
        
        // Find the corresponding device in the browser's list by its label
        const browserDevice = browserAudioDevices.find(device => 
            device.kind === 'audioinput' && device.label.startsWith(selectedDeviceName)
        );

        if (!browserDevice) {
            logStatus(`Could not find matching microphone '${selectedDeviceName}' in browser. Meter may use default.`, 'error');
            updateStatus(elements.statusMic, false, '', 'Device mismatch');
            return;
        }

        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: { deviceId: { exact: browserDevice.deviceId } } });
            
            const audioContext = new (window.AudioContext || window.webkitAudioContext)();
            const analyser = audioContext.createAnalyser();
            const source = audioContext.createMediaStreamSource(stream);
            
            source.connect(analyser);
            analyser.fftSize = 256;
            const dataArray = new Uint8Array(analyser.frequencyBinCount);
            
            audioMeterResources = { stream, context: audioContext, source, analyser };

            function draw() {
                if (audioMeterResources.context.state === 'closed') return; // Stop drawing if context is closed
                requestAnimationFrame(draw);
                analyser.getByteFrequencyData(dataArray);
                const avg = dataArray.reduce((a, b) => a + b) / dataArray.length;
                const volume = Math.min(100, (avg / 128.0) * 150);
                elements.audioMeter.style.width = `${volume}%`;
            }
            draw();
            updateStatus(elements.statusMic, true, 'Microphone ready');
        } catch (err) {
            logStatus(`Client audio meter error for ${selectedDeviceName}: ${err.message}`, 'error');
            updateStatus(elements.statusMic, false, '', 'Meter error');
        }
    }

    function addAiChannel(defaultLang = null) {
        const newChannel = elements.channelTemplate.content.cloneNode(true);
        const select = newChannel.querySelector('.target-language-select');
        targetLanguageOptions.forEach(([name, code]) => {
            select.add(new Option(name, code));
        });
        if (defaultLang) select.value = defaultLang;

        newChannel.querySelector('.remove-channel-btn').onclick = (e) => {
            e.target.closest('.ai-channel-item').remove();
            updateUIDependencies();
        };
        elements.channelsList.appendChild(newChannel);
        updateUIDependencies();
    }

    function updateUIDependencies() {
        const isRunning = document.body.dataset.isRunning === 'true';
        if (isRunning) return;

        const sourceLangOk = !!elements.inputLanguage.value;
        updateStatus(elements.statusInputLang, sourceLangOk, 'Input language selected', 'Input language not selected');
        
        const outputLangOk = elements.channelsList.childElementCount > 0;
        updateStatus(elements.statusOutputLang, outputLangOk, 'Output channel configured', 'No output channel configured');
        
        const canStart = sourceLangOk && outputLangOk;
        elements.startStopButton.disabled = !canStart;
        
        const translationStatusText = elements.statusTranslation.querySelector('span');
        if (canStart) {
            translationStatusText.textContent = 'Ready to translate';
            translationStatusText.className = 'text-yellow-400';
        } else {
            translationStatusText.textContent = 'Translation Inactive';
            translationStatusText.className = 'text-slate-400';
        }
    }

    function setRunningState(isRunning) {
        document.body.dataset.isRunning = isRunning;
        const inputs = document.querySelectorAll('#conference-name, #audio-input, #input-language, .target-language-select, .remove-channel-btn, #add-channel-btn');
        inputs.forEach(input => input.disabled = isRunning);
        
        const translationStatusText = elements.statusTranslation.querySelector('span');
        if (isRunning) {
            elements.startStopButton.textContent = 'Stop Translation';
            elements.startStopButton.classList.remove('btn-primary');
            elements.startStopButton.classList.add('btn-danger');
            translationStatusText.textContent = 'Translation Active';
            translationStatusText.className = 'text-green-400 font-bold animate-pulse';
            elements.transcriptionContainer.textContent = 'Listening...';
            // Disable settings link
            elements.settingsLink.classList.add('opacity-50', 'pointer-events-none');
        } else {
            elements.startStopButton.textContent = 'Start Translation';
            elements.startStopButton.classList.remove('btn-danger');
            elements.startStopButton.classList.add('btn-primary');
            translationStatusText.textContent = 'Translation Inactive';
            translationStatusText.className = 'text-slate-400';
            translationStatusText.classList.remove('animate-pulse');
            elements.transcriptionContainer.textContent = 'Waiting to start...';
            // Enable settings link
            elements.settingsLink.classList.remove('opacity-50', 'pointer-events-none');
            // When stopping, the client-side meter continues, so no need to reset it.
            updateUIDependencies();
        }
    }

    async function startStopTranslation() {
        const isRunning = document.body.dataset.isRunning === 'true';
        
        if (isRunning) {
            // Stop the translation
            try {
                await fetch('/api/stop', { method: 'POST' });
                logStatus('Translation stopped by user.');
            } catch (error) {
                logStatus(`Error stopping translation: ${error.message}`, 'error');
            } finally {
                setRunningState(false);
            }
        } else {
            // Start the translation: save settings first, then start
            await saveSettings(true); // Save settings silently before starting
            try {
                // Start translation
                setRunningState(true); // Visually start
                const startResponse = await fetch('/api/start', { method: 'POST' });
                if (!startResponse.ok) {
                    const errorData = await startResponse.json();
                    throw new Error(errorData.message || 'Failed to start translation.');
                }
                logStatus('Translation started successfully.');

            } catch (error) {
                logStatus(`Error: ${error.message}`, 'error');
                setRunningState(false); // Revert visual state on error
            }
        }
    }

    async function saveSettings(silent = false) {
        const outputChannels = Array.from(elements.channelsList.querySelectorAll('.ai-channel-item'))
            .map(ch => ch.querySelector('.target-language-select').value);

        const settingsToSave = {
            conference_name: elements.conferenceName.value,
            input_device_name: elements.audioInput.options[elements.audioInput.selectedIndex].text.split(' (')[0], // Save only the name without host API
            input_device_id: elements.audioInput.value, // Save the ID for actual use
            input_device_host_api: elements.audioInput.options[elements.audioInput.selectedIndex].text.includes('(') ? elements.audioInput.options[elements.audioInput.selectedIndex].text.split('(')[1].slice(0, -1) : null, // Extract host API
            source_lang: elements.inputLanguage.value,
            output_channels: outputChannels,
        };

        try {
            const saveResponse = await fetch('/api/settings', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(settingsToSave)
            });
            if (!saveResponse.ok) throw new Error('Failed to save settings.');
            
            if (!silent) {
                logStatus('Settings saved successfully.');
                const originalText = elements.saveChangesButton.textContent;
                elements.saveChangesButton.textContent = 'Saved!';
                setTimeout(() => {
                    elements.saveChangesButton.textContent = originalText;
                }, 2000);
            }
        } catch (error) {
            logStatus(`Error saving settings: ${error.message}`, 'error');
            if(!silent) alert(`Error saving settings: ${error.message}`);
        }
    }
 
     function copyListenerLink() {
        const link = elements.listenerLink.value;
        if (!link.startsWith('http')) return;
        navigator.clipboard.writeText(link).then(() => {
            const originalIcon = elements.copyLinkBtn.innerHTML;
            elements.copyLinkBtn.innerHTML = `<svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6 text-green-400" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7" /></svg>`;
            setTimeout(() => { elements.copyLinkBtn.innerHTML = originalIcon; }, 2000);
        });
    }

    function showQRCode() {
        const link = elements.listenerLink.value;
        if (!link.startsWith('http')) {
            alert('Listener link is not available yet.');
            return;
        }
        elements.qrCodeContainer.innerHTML = '';
        QRCode.toDataURL(link, { width: 256, margin: 1, color: { dark: '#FFFFFF', light: '#475569' } })
            .then(url => {
                const img = document.createElement('img');
                img.src = url;
                img.className = 'rounded-md';
                elements.qrCodeContainer.appendChild(img);
                elements.qrCodeLink.href = link;
                elements.qrCodeLink.textContent = link;
                elements.qrCodeModal.classList.remove('hidden');
            })
            .catch(err => {
                logStatus(`QR Code generation error: ${err.message}`, 'error');
            });
    }
    
    // Initial Setup
    fetchConfig();
    setupWebSocket();

    // Event Listeners
    elements.audioInput.onchange = handleAudioDeviceChange;
    elements.inputLanguage.onchange = updateUIDependencies;
    elements.addChannelBtn.onclick = () => addAiChannel(targetLanguageOptions[0]?.[1]);
    elements.startStopButton.onclick = startStopTranslation;
    elements.saveChangesButton.onclick = () => saveSettings(false);
    elements.copyLinkBtn.onclick = copyListenerLink;
    elements.generateQrBtn.onclick = showQRCode;
    elements.qrCodeCloseBtn.onclick = () => elements.qrCodeModal.classList.add('hidden');
    elements.qrCodeModal.onclick = (e) => {
        if (e.target === elements.qrCodeModal) elements.qrCodeModal.classList.add('hidden');
    };
});