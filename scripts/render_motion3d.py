"""Render a declarative Blender job and master it using audio_studio."""
import argparse,json,subprocess
from pathlib import Path
def main():
    p=argparse.ArgumentParser();p.add_argument('job',type=Path);p.add_argument('--out-dir',type=Path,required=True);p.add_argument('--preview',action='store_true');p.add_argument('--visual-only',action='store_true');a=p.parse_args()
    job=a.job.resolve();out=a.out_dir.resolve();out.mkdir(parents=True,exist_ok=True)
    config=json.loads(job.read_text());fps=int(config.get('fps',30));duration=round(config['duration']*fps)/fps
    frames=out/'frames'
    if frames.exists() and any(frames.glob('frame_*.png')):raise ValueError('Choose a fresh output directory')
    cmd=['blender','-b','-t','4','--python-exit-code','1','--python',str(Path(__file__).with_name('blender_motion.py')),'--',str(job),str(frames)]
    if a.preview:cmd+=['--preview']
    subprocess.run(cmd,check=True)
    if a.preview:return
    if len(list(frames.glob('frame_*.png')))!=round(duration*fps):raise RuntimeError('Incomplete render')
    if a.visual_only:
        subprocess.run(['ffmpeg','-y','-v','error','-framerate',str(fps),'-i',str(frames/'frame_%04d.png'),'-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(out/'video.mp4')],check=True)
        subprocess.run(['ffmpeg','-v','error','-i',str(out/'video.mp4'),'-f','null','-'],check=True)
        return
    import audio_studio
    audio=dict(config.get('audio',{}));audio['duration']=duration;audio.setdefault('preset','cinematic')
    for k in ('music','voice'):
        if audio.get(k):audio[k]=str((job.parent/audio[k]).resolve())
    audio_studio.export(audio,out/'audio.wav')
    subprocess.run(['ffmpeg','-y','-v','error','-framerate',str(fps),'-i',str(frames/'frame_%04d.png'),'-i',str(out/'audio.wav'),'-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',str(out/'video.mp4')],check=True)
    subprocess.run(['ffmpeg','-v','error','-i',str(out/'video.mp4'),'-f','null','-'],check=True)
if __name__=='__main__':main()

