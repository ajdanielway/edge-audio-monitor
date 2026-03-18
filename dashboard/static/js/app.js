/**
 * Main application — connects WebSocket events to UI components.
 */
(function() {
    const ws = window.wsManager;
    const meter = window.dbMeter;
    const spectrum = window.spectrumDisplay;
    const events = window.eventLog;
    const alerts = window.alertLog;

    // Wire up WebSocket message handlers
    ws.on('audio_level', (msg) => {
        meter.update(msg.data.db, msg.data.peak_db);
    });

    ws.on('fft_spectrum', (msg) => {
        spectrum.update(msg.data.frequencies, msg.data.magnitudes);
    });

    ws.on('sound_event', (msg) => {
        events.addEvent(
            msg.data.event,
            msg.data.confidence,
            msg.data.source || 'local',
            msg.timestamp
        );
    });

    ws.on('recording_saved', (msg) => {
        events.attachRecording(msg.data.filename);
    });

    ws.on('alert', (msg) => {
        alerts.addAlert(
            msg.data.rule_name,
            msg.data.event_type,
            msg.data.confidence,
            msg.data.message,
            msg.timestamp
        );
    });

    // Start connection
    ws.connect();

    // Resize canvases to fit containers
    function resizeCanvases() {
        const specCanvas = document.getElementById('spectrum');
        if (specCanvas) {
            const rect = specCanvas.parentElement.getBoundingClientRect();
            specCanvas.width = Math.floor(rect.width - 40);  // minus padding
        }
    }

    window.addEventListener('resize', resizeCanvases);
    resizeCanvases();
})();
