// Speaks each line of a narration with Kokoro-82M (q8, on the CPU) and writes line_01.wav, line_02.wav, ...
// (24 kHz mono), one file per line so a project's voice.py can trim, space and time them.
//
// Setup, once, in any folder K:   npm install kokoro-js      (the model downloads on first use)
// Usage: node tools/kokoro_lines.mjs <K> <lines.json> <out dir> [voice=am_michael] [speed=1.1]
import { join } from 'node:path';
import { readFileSync, mkdirSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const [, , ttsDir, linesPath, outDir, voice = 'am_michael', speed = '1.1'] = process.argv;
const { KokoroTTS } = await import(pathToFileURL(join(ttsDir, 'node_modules', 'kokoro-js', 'dist', 'kokoro.js')).href);
const tts = await KokoroTTS.from_pretrained('onnx-community/Kokoro-82M-v1.0-ONNX', { dtype: 'q8', device: 'cpu' });
mkdirSync(outDir, { recursive: true });
const lines = JSON.parse(readFileSync(linesPath, 'utf8'));
for (const [i, text] of lines.entries()) {
  const audio = await tts.generate(text, { voice, speed: Number(speed) });
  const name = `line_${String(i + 1).padStart(2, '0')}.wav`;
  await audio.save(join(outDir, name));
  console.log(`${name} ${(audio.audio.length / audio.sampling_rate).toFixed(2)}s  ${text}`);
}
