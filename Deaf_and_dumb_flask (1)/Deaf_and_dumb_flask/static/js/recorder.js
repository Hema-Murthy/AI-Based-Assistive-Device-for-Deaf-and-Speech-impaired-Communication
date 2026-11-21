/**
 * WavRecorder — records a fixed duration of microphone audio and
 * resolves with a 16-bit PCM WAV Blob. Implemented with plain
 * Web Audio API nodes (no external libraries, no server-side ffmpeg
 * needed to decode the result).
 */
class WavRecorder {
  constructor() {
    this.audioCtx = null;
    this.stream = null;
    this.processor = null;
    this.source = null;
    this.chunks = [];
    this.sampleRate = 44100;
  }

  async record(seconds) {
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });

    const AudioContextCls = window.AudioContext || window.webkitAudioContext;
    this.audioCtx = new AudioContextCls();
    this.sampleRate = this.audioCtx.sampleRate;

    this.source = this.audioCtx.createMediaStreamSource(this.stream);
    this.processor = this.audioCtx.createScriptProcessor(4096, 1, 1);
    this.chunks = [];

    this.source.connect(this.processor);
    // ScriptProcessor requires a destination connection to fire onaudioprocess
    // in every browser; route through a silent gain node so nothing is heard.
    const silence = this.audioCtx.createGain();
    silence.gain.value = 0;
    this.processor.connect(silence);
    silence.connect(this.audioCtx.destination);

    this.processor.onaudioprocess = (e) => {
      const data = e.inputBuffer.getChannelData(0);
      this.chunks.push(new Float32Array(data));
    };

    await new Promise((resolve) => setTimeout(resolve, seconds * 1000));

    return this._finish();
  }

  _finish() {
    this.processor.disconnect();
    this.source.disconnect();
    this.stream.getTracks().forEach((t) => t.stop());

    const length = this.chunks.reduce((sum, c) => sum + c.length, 0);
    const merged = new Float32Array(length);
    let offset = 0;
    for (const c of this.chunks) {
      merged.set(c, offset);
      offset += c.length;
    }

    const wavBlob = this._encodeWav(merged, this.sampleRate);
    this.audioCtx.close();
    return wavBlob;
  }

  _encodeWav(samples, sampleRate) {
    const buffer = new ArrayBuffer(44 + samples.length * 2);
    const view = new DataView(buffer);

    const writeStr = (offset, str) => {
      for (let i = 0; i < str.length; i++) view.setUint8(offset + i, str.charCodeAt(i));
    };

    writeStr(0, "RIFF");
    view.setUint32(4, 36 + samples.length * 2, true);
    writeStr(8, "WAVE");
    writeStr(12, "fmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);   // PCM
    view.setUint16(22, 1, true);   // mono
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    writeStr(36, "data");
    view.setUint32(40, samples.length * 2, true);

    let offset = 44;
    for (let i = 0; i < samples.length; i++, offset += 2) {
      const s = Math.max(-1, Math.min(1, samples[i]));
      view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    }

    return new Blob([view], { type: "audio/wav" });
  }
}
