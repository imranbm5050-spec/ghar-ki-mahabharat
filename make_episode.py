"""One command: voices/epNN/*.mp3 -> video. usage: python3 make_episode.py 03"""
import sys, os, subprocess
ep = sys.argv[1]
root = os.path.dirname(os.path.abspath(__file__))
work = os.path.join(root, 'work', 'ep' + ep)
os.makedirs(os.path.join(root, 'out'), exist_ok=True)
subprocess.run([sys.executable, os.path.join(root, 'tools/import_voice.py'), os.path.join(root, 'voices', 'ep' + ep), work], check=True)
out = os.path.join(root, 'out', 'Ep%s.mp4' % ep)
subprocess.run([sys.executable, os.path.join(root, 'tools/assemble.py'), os.path.join(root, 'episodes', 'ep%s.json' % ep), '--work', work, '--render', out], check=True)
print('DONE', out)
