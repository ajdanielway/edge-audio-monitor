/**
 * Canvas-based frequency spectrum visualizer.
 */
class SpectrumDisplay {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas.getContext('2d');
        this.frequencies = [];
        this.magnitudes = [];
    }

    update(frequencies, magnitudes) {
        this.frequencies = frequencies;
        this.magnitudes = magnitudes;
        this.draw();
    }

    draw() {
        const w = this.canvas.width;
        const h = this.canvas.height;
        const ctx = this.ctx;
        const padding = { top: 10, right: 10, bottom: 30, left: 50 };
        const plotW = w - padding.left - padding.right;
        const plotH = h - padding.top - padding.bottom;

        ctx.clearRect(0, 0, w, h);

        // Background
        ctx.fillStyle = '#0f1117';
        ctx.fillRect(0, 0, w, h);

        if (this.magnitudes.length === 0) return;

        // Find max magnitude for scaling
        const maxMag = Math.max(...this.magnitudes, 0.001);
        const barCount = this.magnitudes.length;
        const barWidth = Math.max(1, plotW / barCount);

        // Draw bars
        const grad = ctx.createLinearGradient(0, padding.top + plotH, 0, padding.top);
        grad.addColorStop(0, '#3b82f6');
        grad.addColorStop(0.5, '#8b5cf6');
        grad.addColorStop(1, '#ec4899');

        ctx.fillStyle = grad;
        for (let i = 0; i < barCount; i++) {
            const barH = (this.magnitudes[i] / maxMag) * plotH;
            const x = padding.left + i * barWidth;
            const y = padding.top + plotH - barH;
            ctx.fillRect(x, y, Math.max(barWidth - 1, 1), barH);
        }

        // X-axis labels (frequency)
        ctx.fillStyle = '#6b7280';
        ctx.font = '10px monospace';
        ctx.textAlign = 'center';
        const freqLabels = [100, 500, 1000, 2000, 4000, 8000];
        const maxFreq = this.frequencies[this.frequencies.length - 1] || 8000;
        for (const freq of freqLabels) {
            if (freq > maxFreq) continue;
            const x = padding.left + (freq / maxFreq) * plotW;
            ctx.fillText(freq >= 1000 ? `${freq / 1000}k` : `${freq}`, x, h - 8);
        }

        // Y-axis label
        ctx.save();
        ctx.translate(12, padding.top + plotH / 2);
        ctx.rotate(-Math.PI / 2);
        ctx.textAlign = 'center';
        ctx.fillText('Magnitude', 0, 0);
        ctx.restore();

        // X-axis label
        ctx.textAlign = 'center';
        ctx.fillText('Hz', padding.left + plotW / 2, h - 2);
    }
}

window.spectrumDisplay = new SpectrumDisplay('spectrum');
