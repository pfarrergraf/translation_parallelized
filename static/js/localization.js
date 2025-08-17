export const translations = {
    en: {
        // General
        start: 'Start',
        stop: 'Stop',
        cancel: 'Cancel',
        add: 'Add',

        // Dashboard
        dashboard: 'Dashboard',
        settings: 'Settings',
        conferenceDetails: 'Conference Details',
        conferenceName: 'Conference Name',
        listenerLink: 'Listener Link',
        copyLink: 'Copy Link',
        showQRCode: 'Show QR Code',
        input: 'Input',
        audioInput: 'Audio Input',
        inputLanguageSpoken: 'Input Language (Spoken)',
        audioLevel: 'Audio Level',
        outputChannels: 'Output Channels',
        systemStatus: 'System Status',
        log: 'Log',
        waitingToStart: 'Waiting to start...',
        startTranslation: 'Start Translation',
        stopTranslation: 'Stop Translation',

        // Statuses
        micReady: 'Microphone ready',
        micError: 'Microphone not available',
        inputLangSelected: 'Input language selected',
        inputLangError: 'Input language not selected',
        outputChannelReady: 'Output channel configured',
        outputChannelError: 'No output channel configured',
        translationActive: 'Translation Active',
        translationInactive: 'Translation Inactive',
        
        // Settings
        appSettings: 'Application Settings',
        aiModelConfig: 'AI & Model Configuration',
        aiModelConfigDesc: 'Adjust the core models for transcription and translation. Larger models are more accurate but require more processing power.',
        translationModelSize: 'Translation Model Size',
        processingBlockSize: 'Processing Block Size',
        ttsVoice: 'Text-to-Speech (TTS) Voice',
        ttsVoiceDesc: 'Choose the voice and model for the translated audio output. Availability depends on your ElevenLabs API key.',
        voice: 'Voice',
        ttsModel: 'TTS Model',
        saveSettings: 'Save Settings',
        
        // Listener Pages
        selectLanguage: 'Select Your Language',
        pleaseSelectLanguage: 'Please select your listening language.',
        startListening: 'Start Listening',
        listeningTo: 'Listening to',
        connecting: 'Connecting to audio stream...',
        connectionEstablished: 'Connection established. Waiting for audio...',
        streamFinished: 'Stream finished.',
        connectionLost: 'Connection lost. Reconnecting...',
        connectionError: 'Connection error.',
        playingAudio: 'Playing audio...',
        waitingForAudio: 'Waiting for next audio clip...',
    },
    de: {
        // General
        start: 'Starten',
        stop: 'Stoppen',
        cancel: 'Abbrechen',
        add: 'Hinzufügen',

        // Dashboard
        dashboard: 'Instrumententafel',
        settings: 'Einstellungen',
        conferenceDetails: 'Konferenzdetails',
        conferenceName: 'Konferenzname',
        listenerLink: 'Zuhörer-Link',
        copyLink: 'Link kopieren',
        showQRCode: 'QR-Code anzeigen',
        input: 'Eingabe',
        audioInput: 'Audio-Eingang',
        inputLanguageSpoken: 'Eingabesprache (Gesprochen)',
        audioLevel: 'Audiopegel',
        outputChannels: 'Ausgabekanäle',
        systemStatus: 'Systemstatus',
        log: 'Protokoll',
        waitingToStart: 'Warte auf Start...',
        startTranslation: 'Übersetzung starten',
        stopTranslation: 'Übersetzung stoppen',

        // Statuses
        micReady: 'Mikrofon bereit',
        micError: 'Mikrofon nicht verfügbar',
        inputLangSelected: 'Eingabesprache ausgewählt',
        inputLangError: 'Eingabesprache nicht ausgewählt',
        outputChannelReady: 'Ausgabekanal konfiguriert',
        outputChannelError: 'Kein Ausgabekanal konfiguriert',
        translationActive: 'Übersetzung aktiv',
        translationInactive: 'Übersetzung inaktiv',

        // Settings
        appSettings: 'Anwendungseinstellungen',
        aiModelConfig: 'KI & Modellkonfiguration',
        aiModelConfigDesc: 'Passen Sie die Kernmodelle für Transkription und Übersetzung an. Größere Modelle sind genauer, benötigen aber mehr Rechenleistung.',
        translationModelSize: 'Größe des Übersetzungsmodells',
        processingBlockSize: 'Verarbeitungsblockgröße',
        ttsVoice: 'Text-to-Speech (TTS) Stimme',
        ttsVoiceDesc: 'Wählen Sie die Stimme und das Modell für die übersetzte Audioausgabe. Die Verfügbarkeit hängt von Ihrem ElevenLabs API-Schlüssel ab.',
        voice: 'Stimme',
        ttsModel: 'TTS-Modell',
        saveSettings: 'Einstellungen speichern',

        // Listener Pages
        selectLanguage: 'Wählen Sie Ihre Sprache',
        pleaseSelectLanguage: 'Bitte wählen Sie Ihre Hörsprache aus.',
        startListening: 'Zuhören starten',
        listeningTo: 'Höre',
        connecting: 'Verbinde mit Audiostream...',
        connectionEstablished: 'Verbindung hergestellt. Warte auf Audio...',
        streamFinished: 'Stream beendet.',
        connectionLost: 'Verbindung verloren. Erneuter Verbindungsaufbau...',
        connectionError: 'Verbindungsfehler.',
        playingAudio: 'Spiele Audio ab...',
        waitingForAudio: 'Warte auf nächsten Audioclip...',
    }
};

export function setLanguage(lang) {
    if (!['en', 'de'].includes(lang)) {
        lang = 'en'; // Default to English
    }
    localStorage.setItem('displayLanguage', lang);
    
    document.querySelectorAll('[data-i18n-key]').forEach(element => {
        const key = element.getAttribute('data-i18n-key');
        if (translations[lang]?.[key]) {
            const translation = translations[lang][key];
            if (element.tagName === 'INPUT' || element.tagName === 'TEXTAREA') {
                element.placeholder = translation;
            } else {
                element.textContent = translation;
            }
        }
    });
}

export function getInitialLanguage() {
    return localStorage.getItem('displayLanguage') || 'en';
}