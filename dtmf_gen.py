#!/usr/bin/env python3
"""dtmf_gen - DTMF tone generator and decoder."""
import argparse, math, struct

DTMF = {
    '1':(697,1209),'2':(697,1336),'3':(697,1477),'A':(697,1633),
    '4':(770,1209),'5':(770,1336),'6':(770,1477),'B':(770,1633),
    '7':(852,1209),'8':(852,1336),'9':(852,1477),'C':(852,1633),
    '*':(941,1209),'0':(941,1336),'#':(941,1477),'D':(941,1633),
}
ROWS = [697, 770, 852, 941]; COLS = [1209, 1336, 1477, 1633]

def generate_tone(digit, duration=0.2, sr=8000):
    if digit not in DTMF: return []
    f1, f2 = DTMF[digit]
    n = int(sr * duration)
    return [0.5*(math.sin(2*math.pi*f1*t/sr) + math.sin(2*math.pi*f2*t/sr)) for t in range(n)]

def generate_sequence(digits, tone_dur=0.2, gap_dur=0.05, sr=8000):
    samples = []
    for d in digits:
        samples.extend(generate_tone(d, tone_dur, sr))
        samples.extend([0] * int(sr * gap_dur))
    return samples

def write_wav(path, samples, sr=8000):
    n = len(samples)
    with open(path, 'wb') as f:
        f.write(b'RIFF'); f.write(struct.pack('<I', 36 + n*2))
        f.write(b'WAVEfmt '); f.write(struct.pack('<IHHIIHH', 16, 1, 1, sr, sr*2, 2, 16))
        f.write(b'data'); f.write(struct.pack('<I', n*2))
        for s in samples: f.write(struct.pack('<h', max(-32767, min(32767, int(s*32767)))))

def goertzel(samples, freq, sr):
    n = len(samples)
    k = int(0.5 + n * freq / sr)
    w = 2 * math.pi * k / n
    coeff = 2 * math.cos(w)
    s0 = s1 = s2 = 0
    for sample in samples:
        s0 = sample + coeff * s1 - s2; s2 = s1; s1 = s0
    return math.sqrt(s1*s1 + s2*s2 - coeff*s1*s2) / n

def decode_tone(samples, sr=8000):
    row_mags = [(f, goertzel(samples, f, sr)) for f in ROWS]
    col_mags = [(f, goertzel(samples, f, sr)) for f in COLS]
    row_f = max(row_mags, key=lambda x: x[1])
    col_f = max(col_mags, key=lambda x: x[1])
    for digit, (r, c) in DTMF.items():
        if r == row_f[0] and c == col_f[0]: return digit
    return '?'

def main():
    p = argparse.ArgumentParser(description="DTMF generator/decoder")
    sub = p.add_subparsers(dest="cmd")
    gen = sub.add_parser("generate"); gen.add_argument("digits"); gen.add_argument("-o", "--output", default="dtmf.wav")
    dec = sub.add_parser("decode"); dec.add_argument("digits", help="Test decode of generated tones")
    args = p.parse_args()
    if args.cmd == "generate":
        samples = generate_sequence(args.digits)
        write_wav(args.output, samples)
        print(f"Generated DTMF for '{args.digits}' -> {args.output}")
    elif args.cmd == "decode":
        for d in args.digits:
            samples = generate_tone(d)
            detected = decode_tone(samples)
            print(f"  '{d}' -> detected '{detected}' {'OK' if d == detected else 'FAIL'}")

if __name__ == "__main__":
    main()
