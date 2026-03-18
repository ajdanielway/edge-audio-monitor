/**
 * Canvas-based vertical dB meter with color gradient.
 */
class DbMeter {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas.getContext('2d');
        this.dbValue = -100;
        this.peakDb = -100;
        this.peakHoldDb = -100;
        this.peakDecay = 0;

        // dB range
        this.minDb = -80;
        this.maxDb = 0;
    }

    update(db, peakDb) {
        this.dbValue = Math.max(this.minDb, Math.min(this.maxDb, db));
        this.peakDb = Math.max(this.minDb, Math.min(this.maxDb, peakDb));

        // Peak hold with decay
        if (this.peakDb > this.peakHoldDb) {
            this.peakHoldDb = this.peakDb;
            this.peakDecay = 0;
        } else {
            this.peakDecay += 0.3;
            this.peakHoldDb -= this.peakDecay;
            if (this.peakHoldDb < this.minDb) this.peakHoldDb = this.minDb;
        }

        this.draw();

        // Update text displays
        const dbEl = document.getElementById('db-value');
        const peakEl = document.getElementById('peak-value');
        if (dbEl) dbEl.textContent = `${Math.round(db)} dB`;
        if (peakEl) peakEl.textContent = `Peak: ${Math.round(peakDb)} dB`;

        // Color the dB text based on level
        if (dbEl) {
            if (db > -10) dbEl.style.color = '#ef4444';
            else if (db > -30) dbEl.style.color = '#facc15';
            else dbEl.style.color = '#4ade80';
        }
    }

    draw() {
        const w = this.canvas.width;
        const h = this.canvas.height;
        const ctx = this.ctx;
        const padding = 10;
        const barWidth = w - padding * 2;
        const barHeight = h - padding * 2;

        ctx.clearRect(0, 0, w, h);

        // Background
        ctx.fillStyle = '#0f1117';
        ctx.fillRect(padding, padding, barWidth, barHeight);

        // Meter fill
        const range = this.maxDb - this.minDb;
        const level = (this.dbValue - this.minDb) / range;
        const fillHeight = barHeight * level;

        // Gradient: green -> yellow -> red
        const grad = ctx.createLinearGradient(0, h - padding, 0, padding);
        grad.addColorStop(0, '#22c55e');
        grad.addColorStop(0.6, '#facc15');
        grad.addColorStop(0.85, '#f97316');
        grad.addColorStop(1, '#ef4444');

        ctx.fillStyle = grad;
        ctx.fillRect(padding, h - padding - fillHeight, barWidth, fillHeight);

        // Peak hold line
        const peakLevel = (this.peakHoldDb - this.minDb) / range;
        const peakY = h - padding - barHeight * peakLevel;
        ctx.strokeStyle = '#fff';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(padding, peakY);
        ctx.lineTo(padding + barWidth, peakY);
        ctx.stroke();

        // Scale marks
        ctx.fillStyle = '#6b7280';
        ctx.font = '10px monospace';
        ctx.textAlign = 'right';
        for (let db = this.minDb; db <= this.maxDb; db += 10) {
            const y = h - padding - barHeight * ((db - this.minDb) / range);
            ctx.fillText(`${db}`, padding - 3, y + 3);
            ctx.strokeStyle = '#2a2d3a';
            ctx.lineWidth = 0.5;
            ctx.beginPath();
            ctx.moveTo(padding, y);
            ctx.lineTo(padding + barWidth, y);
            ctx.stroke();
        }
    }
}

window.dbMeter = new DbMeter('db-meter');
