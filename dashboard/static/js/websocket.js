/**
 * WebSocket connection manager with automatic reconnection.
 */
class WSManager {
    constructor() {
        this.ws = null;
        this.handlers = {};
        this.reconnectDelay = 1000;
        this.maxReconnectDelay = 30000;
        this.currentDelay = this.reconnectDelay;
    }

    connect() {
        const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
        const url = `${protocol}//${location.host}/ws`;

        this.setStatus('connecting');
        this.ws = new WebSocket(url);

        this.ws.onopen = () => {
            this.setStatus('connected');
            this.currentDelay = this.reconnectDelay;
        };

        this.ws.onmessage = (evt) => {
            try {
                const msg = JSON.parse(evt.data);
                const callbacks = this.handlers[msg.type] || [];
                callbacks.forEach(cb => cb(msg));
            } catch (e) {
                console.error('Failed to parse WS message:', e);
            }
        };

        this.ws.onclose = () => {
            this.setStatus('disconnected');
            this.scheduleReconnect();
        };

        this.ws.onerror = () => {
            this.ws.close();
        };
    }

    on(eventType, callback) {
        if (!this.handlers[eventType]) {
            this.handlers[eventType] = [];
        }
        this.handlers[eventType].push(callback);
    }

    setStatus(status) {
        const indicator = document.getElementById('status-indicator');
        const text = document.getElementById('status-text');
        if (indicator) {
            indicator.className = 'status ' + status;
        }
        if (text) {
            text.textContent = status.charAt(0).toUpperCase() + status.slice(1);
        }
    }

    scheduleReconnect() {
        setTimeout(() => {
            this.currentDelay = Math.min(this.currentDelay * 1.5, this.maxReconnectDelay);
            this.connect();
        }, this.currentDelay);
    }
}

window.wsManager = new WSManager();
