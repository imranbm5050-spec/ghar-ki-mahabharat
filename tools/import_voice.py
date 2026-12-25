"""Import ElevenLabs (or any) per-beat audio into the pipeline.
usage: import_voice.py <folder_with_files> <workdir>
Files must be named by beat number: 01.mp3 ... 15.mp3 (also .wav/.m4a). Each is trimmed of silence,
speeded up (max 1.35x) only if longer than 2.72s, then saved as workdir/vNN.wav so assemble.py lip-syncs to it."""
import sys, os, glob, subprocess, json
src, work = sys.argv[1], sys.argv[2]
os.makedirs(work, exist_ok=True)
MAX = 2.72
for i in range(15):
    c = [p for p in glob.glob(os.path.join(src, '%02d.*' % (i + 1))) if p.lower().endswith(('.mp3', '.wav', '.m4a', '.ogg', '.flac'))]
    if not c:
        print('MISSING beat', i + 1); continue
    tmp = os.path.join(work, 'imp%02d.wav' % i)
    trim = "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse"
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', c[0], '-ar', '44100', '-ac', '1', '-af', trim, tmp], check=True)
    d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', tmp]))
    af = 'loudnorm=I=-16:TP=-1.5'
    if d > MAX:
        af = 'atempo=%.3f,' % min(d / MAX, 1.35) + af
    out = os.path.join(work, 'v%02d.wav' % i)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', tmp, '-ar', '44100', '-ac', '1', '-af', af, out], check=True)
    d2 = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out]))
    print('beat %2d  %.2fs -> %.2fs %s' % (i + 1, d, d2, '' if d2 <= 3.0 else '  TOO LONG, shorten the line'))
