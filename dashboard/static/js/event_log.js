/**
 * Event and alert log display components.
 */
class EventLog {
    constructor(containerId, maxItems = 50) {
        this.container = document.getElementById(containerId);
        this.maxItems = maxItems;
        this.items = [];
        this._currentAudio = null;
    }

    addEvent(eventType, confidence, source, timestamp) {
        const time = new Date(timestamp * 1000).toLocaleTimeString();
        const displayName = eventType.replace(/_/g, ' ');
        const confidencePct = Math.round(confidence * 100);

        const item = document.createElement('div');
        item.className = 'event-item';
        item.dataset.eventType = eventType;
        item.dataset.timestamp = timestamp;
        item.innerHTML = `
            <span class="event-badge badge-${eventType}">${displayName}</span>
            <span class="event-confidence">${confidencePct}%</span>
            <span class="event-time">${source} &middot; ${time}</span>
        `;

        // Remove placeholder
        const placeholder = this.container.querySelector('.placeholder');
        if (placeholder) placeholder.remove();

        this.container.insertBefore(item, this.container.firstChild);
        this.items.unshift(item);

        // Trim old entries
        while (this.items.length > this.maxItems) {
            const old = this.items.pop();
            old.remove();
        }
    }

    attachRecording(filename) {
        // Find the most recent event item that doesn't already have a play button
        const item = this.container.querySelector('.event-item:not(:has(.play-btn))');
        if (!item) return;

        const btn = document.createElement('button');
        btn.className = 'play-btn';
        btn.title = 'Play recording';
        btn.textContent = '\u25B6';
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            this._togglePlayback(btn, filename);
        });

        // Insert before the timestamp
        const timeSpan = item.querySelector('.event-time');
        item.insertBefore(btn, timeSpan);
    }

    _togglePlayback(btn, filename) {
        // Stop any currently playing audio
        if (this._currentAudio) {
            this._currentAudio.pause();
            this._currentAudio = null;
            // Reset all buttons
            this.container.querySelectorAll('.play-btn.playing').forEach(b => {
                b.textContent = '\u25B6';
                b.classList.remove('playing');
            });
        }

        if (btn.classList.contains('playing')) {
            return; // Was playing, now stopped
        }

        const audio = new Audio(`/api/recordings/${filename}`);
        this._currentAudio = audio;
        btn.textContent = '\u25A0';
        btn.classList.add('playing');

        audio.addEventListener('ended', () => {
            btn.textContent = '\u25B6';
            btn.classList.remove('playing');
            this._currentAudio = null;
        });

        audio.play().catch(() => {
            btn.textContent = '\u25B6';
            btn.classList.remove('playing');
            this._currentAudio = null;
        });
    }
}


class AlertLog {
    constructor(containerId, maxItems = 30) {
        this.container = document.getElementById(containerId);
        this.maxItems = maxItems;
        this.items = [];
    }

    addAlert(ruleName, eventType, confidence, message, timestamp) {
        const time = new Date(timestamp * 1000).toLocaleTimeString();

        const item = document.createElement('div');
        item.className = 'alert-item';
        item.innerHTML = `
            <span class="event-badge badge-${eventType}">${ruleName}</span>
            <span>${message}</span>
            <span class="event-time">${time}</span>
        `;

        const placeholder = this.container.querySelector('.placeholder');
        if (placeholder) placeholder.remove();

        this.container.insertBefore(item, this.container.firstChild);
        this.items.unshift(item);

        while (this.items.length > this.maxItems) {
            const old = this.items.pop();
            old.remove();
        }
    }
}

window.eventLog = new EventLog('event-log');
window.alertLog = new AlertLog('alert-log');
