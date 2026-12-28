# builds radio voice sprites:  python tools/build_voice.py <phrases.json> <piper model dir> <role>
import sys, hashlib, json, io, wave, subprocess, os, numpy as np
from piper import PiperVoice, SynthesisConfig
V = json.load(open(sys.argv[1])); D = sys.argv[2]; role = sys.argv[3]
M = dict(gnd=('en-gb-southern_english_female-low', .92, None), twr=('en-us-libritts-high', 1.3, 8), app=('en-us-libritts-high', .92, 14), pilot=('en-us-libritts-high', .95, 52), traf=('en-us-libritts-high', .9, 20), may=('en-us-libritts-high', 1.12, 52), sar=('en-us-libritts-high', 1.18, 14))[role]
import onnxruntime as ort
CACHE = os.environ.get('VOICE_CACHE', '')  # a folder that keeps every sentence, so that only new ones are spoken again
v = PiperVoice.load(f'{D}/{M[0]}.onnx'); sr = v.config.sample_rate; cfg = SynthesisConfig(length_scale=M[1], speaker_id=M[2]); out = []; idx = {}; pos = 0.0; SR = 22050
def trim(a):
    e = np.convolve(np.abs(a), np.ones(200) / 200, 'same'); th = max(e.max() * .025, 1e-4); k = np.nonzero(e > th)[0]; return a[max(0, k[0] - int(sr * .02)):k[-1] + int(sr * .05)]
for s in V[role]:
    c = os.path.join(CACHE, hashlib.sha1(repr((M, s)).encode()).hexdigest() + '.npy') if CACHE else ''
    if c and os.path.exists(c): a = np.load(c)
    else:
        b = io.BytesIO(); w = wave.open(b, 'wb'); v.synthesize_wav(s.replace('x-ray', 'x ray') + ('' if s[-1] in '.!?' else '.' if len(s) > 14 else ','), w, syn_config=cfg); w.close(); b.seek(0); w = wave.open(b); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; a = trim(a); a *= .1 / max(np.sqrt((a * a).mean()), 1e-4); a = np.tanh(a * 1.2) / 1.2
        if sr != SR: n = int(len(a) * SR / sr); a = np.interp(np.arange(n) * sr / SR, np.arange(len(a)), a).astype(np.float32)
        if c: np.save(c, a)
    f = int(.006 * SR); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f); idx[s] = [round(pos / SR, 3), round(len(a) / SR, 3)]; out += [a, np.zeros(int(.05 * SR), np.float32)]; pos += len(a) + int(.05 * SR)
x = np.concatenate(out); o = f'assets/voice/{role}.mp3'; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-b:a', '56k', o], input=x.astype(np.float32).tobytes(), check=True)
json.dump(idx, open(f'assets/voice/{role}.json', 'w'), separators=(',', ':')); print(role, len(idx), round(pos / SR), 's', os.path.getsize(o) // 1024, 'kB')
