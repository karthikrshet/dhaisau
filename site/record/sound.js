// Turn a recording into the exact file the importer wants, and check it. No browser parts, so node can test it.
export const RATE = 16000;

/** 16-bit mono WAV from samples between -1 and 1. */
export function wav(samples) {
  const out = new DataView(new ArrayBuffer(44 + samples.length * 2));
  const word = (at, text) => [...text].forEach((c, i) => out.setUint8(at + i, c.charCodeAt(0)));
  word(0, 'RIFF'); out.setUint32(4, 36 + samples.length * 2, true); word(8, 'WAVEfmt ');
  out.setUint32(16, 16, true); out.setUint16(20, 1, true); out.setUint16(22, 1, true);
  out.setUint32(24, RATE, true); out.setUint32(28, RATE * 2, true);
  out.setUint16(32, 2, true); out.setUint16(34, 16, true);
  word(36, 'data'); out.setUint32(40, samples.length * 2, true);
  samples.forEach((s, i) => out.setInt16(44 + i * 2, Math.round(Math.max(-1, Math.min(1, s)) * 32767), true));
  return new Uint8Array(out.buffer);
}

/** The same limits as src/dhaisau/audio.py. Returns a message key, or null when the clip is fine. */
export function problem(samples) {
  const seconds = samples.length / RATE;
  if (seconds < 0.6) return 'short';
  if (seconds > 20) return 'long';
  let power = 0, stuck = 0;
  for (const s of samples) { power += s * s; if (Math.abs(s) >= 0.9999) stuck++; }
  if (10 * Math.log10(power / samples.length || 1e-12) < -50) return 'quiet';
  if (stuck / samples.length > 0.005) return 'loud';
  return null;
}

const TABLE = Uint32Array.from({ length: 256 }, (_, n) => {
  for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1;
  return n;
});
const crc = (data) => ~data.reduce((c, b) => TABLE[(c ^ b) & 255] ^ (c >>> 8), -1) >>> 0;

/** An uncompressed zip. `files` is a list of [name, Uint8Array]. */
export function zip(files) {
  const parts = [], index = [];
  let at = 0;
  for (const [name, data] of files) {
    const label = new TextEncoder().encode(name);
    const head = new DataView(new ArrayBuffer(30)), entry = new DataView(new ArrayBuffer(46));
    const sum = crc(data);
    head.setUint32(0, 0x04034b50, true); head.setUint16(4, 20, true); head.setUint16(12, 0x21, true);
    head.setUint32(14, sum, true); head.setUint32(18, data.length, true); head.setUint32(22, data.length, true);
    head.setUint16(26, label.length, true);
    entry.setUint32(0, 0x02014b50, true); entry.setUint16(4, 20, true); entry.setUint16(6, 20, true); entry.setUint16(14, 0x21, true);
    entry.setUint32(16, sum, true); entry.setUint32(20, data.length, true); entry.setUint32(24, data.length, true);
    entry.setUint16(28, label.length, true); entry.setUint32(42, at, true);
    parts.push(new Uint8Array(head.buffer), label, data);
    index.push(new Uint8Array(entry.buffer), label);
    at += 30 + label.length + data.length;
  }
  const size = index.reduce((n, p) => n + p.length, 0), end = new DataView(new ArrayBuffer(22));
  end.setUint32(0, 0x06054b50, true); end.setUint16(8, files.length, true); end.setUint16(10, files.length, true);
  end.setUint32(12, size, true); end.setUint32(16, at, true);
  return new Blob([...parts, ...index, new Uint8Array(end.buffer)], { type: 'application/zip' });
}
