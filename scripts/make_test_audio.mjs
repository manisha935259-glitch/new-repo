// Test ke liye nakli music aur whoosh banata hai (pehle se ho to chhodta hai)
import fs from 'fs';

const SR = 44100;

const write = (file, samples) => {
  const n = samples.length;
  const buf = Buffer.alloc(44 + n * 2);
  buf.write('RIFF', 0);
  buf.writeUInt32LE(36 + n * 2, 4);
  buf.write('WAVE', 8);
  buf.write('fmt ', 12);
  buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20);
  buf.writeUInt16LE(1, 22);
  buf.writeUInt32LE(SR, 24);
  buf.writeUInt32LE(SR * 2, 28);
  buf.writeUInt16LE(2, 32);
  buf.writeUInt16LE(16, 34);
  buf.write('data', 36);
  buf.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) {
    const v = Math.max(-1, Math.min(1, samples[i]));
    buf.writeInt16LE(Math.round(v * 32767), 44 + i * 2);
  }
  fs.writeFileSync(file, buf);
};

fs.mkdirSync('public/audio', {recursive: true});

if (!fs.existsSync('public/audio/test-music.wav')) {
  const n = SR * 24;
  const s = new Float32Array(n);
  const notes = [110, 164.81, 220, 261.63, 329.63];
  for (let i = 0; i < n; i++) {
    const t = i / SR;
    let v = 0;
    notes.forEach((f, k) => {
      v += Math.sin(2 * Math.PI * f * t + k) * 0.5 + Math.sin(2 * Math.PI * f * 1.003 * t) * 0.3;
    });
    const trem = 0.75 + 0.25 * Math.sin(2 * Math.PI * 0.2 * t);
    s[i] = (v / notes.length) * 0.5 * trem;
  }
  write('public/audio/test-music.wav', s);
}

if (!fs.existsSync('public/audio/test-whoosh.wav')) {
  const dur = 1.4;
  const n = Math.floor(SR * dur);
  const s = new Float32Array(n);
  let lp = 0;
  for (let i = 0; i < n; i++) {
    const t = i / SR;
    const env = Math.pow(Math.sin((Math.PI * t) / dur), 2);
    const a = 0.02 + 0.5 * (t / dur);
    lp += a * (Math.random() * 2 - 1 - lp);
    s[i] = lp * env * 2.2;
  }
  write('public/audio/test-whoosh.wav', s);
    }
