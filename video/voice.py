# One voice clip per script line. A recording of your own at video/voice/<ID>.wav (or .m4a/.mp3) always wins;
# otherwise the Mac's built-in voice reads the line. Writes video/build/voice/<ID>.wav and durations.json.
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(f'{ROOT}/script.json'))
OUT = f'{ROOT}/build/voice'; os.makedirs(OUT, exist_ok=True)
dur = {}
for l in S['lines']:
    mine = next((f'{ROOT}/voice/{l["id"]}.{e}' for e in ('wav', 'm4a', 'mp3', 'aiff') if os.path.exists(f'{ROOT}/voice/{l["id"]}.{e}')), None)
    wav = f'{OUT}/{l["id"]}.wav'
    if mine:
        src = mine
    else:
        src = f'{OUT}/{l["id"]}.aiff'
        subprocess.run(['say', '-v', S['voice']['name'], '-r', str(S['voice']['rate']), '-o', src, l.get('speak', l['text'])], check=True)
    # trim leading/trailing silence a little, normalise loudness, 48 kHz stereo
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', 'silenceremove=start_periods=1:start_threshold=-50dB,areverse,silenceremove=start_periods=1:start_threshold=-50dB,areverse,loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', '-ac', '2', wav], check=True)
    d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', wav]).decode().strip())
    dur[l['id']] = round(d, 2)
    print(f'{l["id"]} {"(yours)" if mine else "(mac)"} {d:5.2f}s  {l["text"][:60]}')
json.dump(dur, open(f'{ROOT}/build/durations.json', 'w'), indent=1)
print('total', round(sum(dur.values()), 1), 's')
