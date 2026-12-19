"""One-time import. Requires imageio-ffmpeg only when rebuilding the assets."""
from pathlib import Path
import subprocess
import tempfile
import wave
import imageio_ffmpeg

root = Path(__file__).resolve().parent
clip = root/'posibles diseños'/'Ni modo, toca invocar a Mahoraga - Arnold Zoldyck (720p, h264).mp4'


def prepare():
    with tempfile.TemporaryDirectory() as folder:
        temp = Path(folder)
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-i',str(clip),
                        '-map','0:a:0','-c:a','pcm_s16le',str(temp/'voice.wav')],check=True)
        with wave.open(str(temp/'voice.wav')) as audio:
            seconds = audio.getnframes()/audio.getframerate()
        if abs(seconds-17.531)>.01:
            raise ValueError('Unexpected invocation duration')
        (root/'assets/sounds/invocation.wav').write_bytes((temp/'voice.wav').read_bytes())


if __name__=='__main__':
    prepare()

