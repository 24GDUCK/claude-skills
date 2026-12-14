import base64, json, os, shutil, subprocess, sys, urllib.request, urllib.error
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = HERE / 'output'
W, H, FPS = 1080, 1920, 30
VIDEO_EXT = {'.mp4', '.mov', '.webm', '.mkv', '.m4v'}

EXAMPLE = {
    "title": ["นางเอกดังที่หายจากจอ", "15 ปี", "วันนี้เธออยู่ที่ไหน?"],
    "voice": "",
    "cover": {"past": "media/past.jpg", "now": "media/now.jpg"},
    "cover_hold": 1.0,
    "popup": {"label": "สี่แผ่นดิน", "line": "จำแม่พลอย", "mark": "ได้ไหม?", "note": "ภาพจากละคร"},
    "scenes": [
        {"text": "hook ตรงกับพาดหัว", "media": "media/s0.mp4", "start": 0, "source": "https://..."},
        {"text": "เล่าต่อ...", "key": "อุ้ม สิริยากร", "sub": "อดีตนางเอกที่หลายคนคิดถึง", "media": "media/s1.mp4", "start": 0, "x": 0.5, "source": "https://..."},
        {"text": "เล่าต่อ...", "key": "ครอบครัวเล็ก ๆ", "sub": "สามีและลูกสาว 2 คน • ภาพย้อนหลัง", "media": "media/p1.jpg", "layout": "photo", "source": "https://..."}
    ],
    "music": "",
    "rights": {"media/s1.mp4": "ที่มาของไฟล์ + เหตุผลที่ใช้ได้"}
}


def run(cmd):
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        sys.exit('ffmpeg ล้มเหลว:\n' + r.stderr[-2500:])
    return r.stdout


def probe(p):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(p)]).strip())


def api_key():
    k = os.environ.get('ELEVENLABS_API_KEY')
    f = HERE / 'credentials' / 'elevenlabs.key'
    if not k and f.exists():
        k = f.read_text(encoding='utf-8').strip()
    if not k:
        sys.exit(f'ไม่มีคีย์ ElevenLabs: ตั้ง ELEVENLABS_API_KEY หรือวางคีย์ใน {f}')
    return k


def scene_offsets(scenes):
    texts = [s['text'].strip() for s in scenes]
    offs, pos = [], 0
    for t in texts:
        offs.append(pos)
        pos += len(t) + 1
    return ' '.join(texts), offs


def cmd_voice(job_path, yes):
    job_path = Path(job_path).resolve()
    job = json.loads(job_path.read_text(encoding='utf-8'))
    text, offs = scene_offsets(job['scenes'])
    print(f'บทยาว {len(text):,} ตัวอักษร (ElevenLabs คิดเครดิตตามตัวอักษร)')
    if not yes:
        print('ยังไม่ยิง ใส่ --yes เพื่อพากย์จริง')
        return
    if not job.get('voice'):
        sys.exit('ใส่ "voice" (voice_id ของ ElevenLabs) ใน job.json ก่อน')
    body = json.dumps({'text': text, 'model_id': job.get('model', 'eleven_v3'), 'language_code': 'th',
                       'voice_settings': {'stability': 0.5, 'similarity_boost': 0.8}}).encode()
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{job['voice']}/with-timestamps?output_format=mp3_44100_128",
        data=body, headers={'xi-api-key': api_key(), 'Content-Type': 'application/json'})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=300))
    except urllib.error.HTTPError as e:
        sys.exit(f'ElevenLabs ตอบ {e.code}: {e.read().decode(errors="replace")[:400]}')
    (job_path.parent / 'narration.mp3').write_bytes(base64.b64decode(d['audio_base64']))
    starts = d['alignment']['character_start_times_seconds']
    times = [0.0] + [starts[min(o, len(starts) - 1)] for o in offs[1:]]
    (job_path.parent / 'timing.json').write_text(json.dumps(times), encoding='utf-8')
    print('narration.mp3 + timing.json', times)



def fit(src, start, dur, fx=0.5, layout='full'):
    """input args + filter chain that turns one source into a W×H clip; fx = crop centre, 0-1 of source width"""
    video = Path(src).suffix.lower() in VIDEO_EXT
    args = ['-stream_loop', '-1', '-ss', str(start), '-i', src] if video else ['-loop', '1', '-framerate', str(FPS), '-i', src]
    cx = lambda w: f"max(0\\,min(iw-{w}\\,iw*{fx:.4f}-{w}/2))"
    if layout == 'photo':
        return args, (f'split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=60:3[bg];'
                      f'[b]scale={W}:{W}:force_original_aspect_ratio=increase,crop={W}:{W}:{cx(W)}:(ih-{W})*0.2[fg];'
                      f'[bg][fg]overlay=0:{int(H*0.125)},setsar=1,fps={FPS}')
    if video:
        return args, f'scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}:{cx(W)}:0,setsar=1,fps={FPS}'
    n = int(dur * FPS) + 1
    return args, (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2}:{cx(W*2)}:0,"
                  f"zoompan=z='1+0.04*on/{n}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps={FPS},setsar=1")


# every shot must share one colour format, because the final join copies the streams
NORM = 'scale=out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1,setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709'
ENC = ['-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-video_track_timescale', '15360', '-an']


def clip(args, chain, n, out):
    run(['ffmpeg', '-y', '-nostdin', *args, '-filter_complex', f'[0:v]{chain},{NORM}[v]', '-map', '[v]', '-frames:v', str(n), *ENC, str(out)])


def caption_on(seg, png, n, out):
    run(['ffmpeg', '-y', '-nostdin', '-i', str(seg), '-loop', '1', '-framerate', str(FPS), '-i', str(png), '-filter_complex',
         f'[1:v]format=rgba,fade=in:st=0:d=0.3:alpha=1[o];[0:v][o]overlay=0:0:shortest=1,{NORM}[v]', '-map', '[v]', '-frames:v', str(n), *ENC, str(out)])


def cmd_render(job_path):
    import face
    FILES.mkdir(exist_ok=True)
    from gfx import Painter, cover_html, popup_html, caption_html
    job_path = Path(job_path).resolve()
    job_dir, slug = job_path.parent, job_path.parent.name
    job = json.loads(job_path.read_text(encoding='utf-8'))
    voice = job_dir / 'narration.mp3'
    if not voice.exists():
        sys.exit('ยังไม่มี narration.mp3 รัน voice --yes ก่อน')
    scenes, total = job['scenes'], probe(voice)
    times = json.loads((job_dir / 'timing.json').read_text()) + [total]
    if len(times) != len(scenes) + 1:
        sys.exit('จำนวนฉากไม่ตรงกับเสียงที่พากย์ไว้ ต้องพากย์ใหม่')
    for i, sc in enumerate(scenes):
        if not sc.get('media'):
            sys.exit(f'ฉาก {i} ไม่มี media')
        if i < 2 and sc.get('no_face'):
            sys.exit(f'ฉาก {i} ต้องเห็นหน้าตัวละครหลัก ใช้ no_face ไม่ได้')
    # frame numbers come from the running clock, so rounding never drifts away from the voice
    marks = [round(x * FPS) for x in times]
    hold = round(float(job.get('cover_hold', 1.0)) * FPS)
    shots = [dict(sc=None, a=0, b=hold)] + [dict(sc=sc, i=i, a=marks[i] if i else hold, b=marks[i + 1]) for i, sc in enumerate(scenes)]
    if any(s['b'] - s['a'] < FPS for s in shots):
        sys.exit('มีช็อตสั้นกว่า 1 วินาที เพิ่มบทหรือลด cover_hold')

    clips, finals, bad = [], [], []
    with Painter() as pt:
        c, boxes = job['cover'], {}
        for side in ('past', 'now'):
            p = (job_dir / c[side]).resolve()
            box, size = face.locate(p, who=c.get(side + '_who', 'largest'))
            if box is None:
                sys.exit(f'ปก: ไม่เจอใบหน้าใน {c[side]} เปลี่ยนภาพ')
            boxes[side] = (p.as_uri(), box, size)
        cover = pt.png(cover_html(boxes['past'], boxes['now'], job['title']), FILES / f'{slug}-cover.png', opaque=True)
        for k, s in enumerate(shots):
            sc, n, t = s['sc'], s['b'] - s['a'], s['a'] / FPS
            d = n / FPS
            seg = FILES / f'{slug}-shot{k:02d}.mp4'
            png, name = None, 'ปก'
            if sc is None:
                clip(['-loop', '1', '-framerate', str(FPS), '-i', str(cover)], 'null', n, seg)
            else:
                i, layout, src = s['i'], sc.get('layout', 'full'), job_dir / sc['media']
                fx = sc.get('x')
                if fx is None:
                    box, size = face.locate(src, sc.get('start', 0), d, sc.get('who', 'largest'))
                    fx = (box[0] + box[2] / 2) / size[0] if box else 0.5
                clip(*fit(str(src), sc.get('start', 0), d, fx, layout), n, seg)
                name, below = f'ฉาก {i}', 0.69 if layout == 'photo' else 0.64
                if i == 0 and job.get('popup'):
                    pop, below = job['popup'], 0.60
                    png, label = pt.png(popup_html(*(pop.get(x) for x in ('label', 'line', 'mark', 'note'))), FILES / f'{slug}-popup.png'), 'ป๊อปอัปกระดาษสมุด'
                elif sc.get('key'):
                    y = 0.81 if layout == 'photo' else 0.69
                    png, label = pt.png(caption_html(sc['key'], sc.get('sub'), y), FILES / f'{slug}-cap{i:02d}.png'), f"ข้อความ: {sc['key']}"
                if not sc.get('no_face'):
                    seen = face.visible(seg, d, below)
                    print(f'ฉาก {i}: เห็นหน้า {seen:.0%} ของช็อต')
                    if seen < 0.6:
                        bad.append(i)
            clips.append({"tr": "v", "url": f"/files/{seg.name}", "name": name, "s": round(t, 3), "in": 0, "out": round(d, 3), "dur": round(d, 3)})
            if png:
                done = job_dir / f'shot{k:02d}.mp4'
                caption_on(seg, png, n, done)
                clips.append({"tr": "f", "fx": "overlay", "url": f"/files/{png.name}", "s": round(t, 3), "in": 0, "out": round(d, 3), "dur": 3600, "name": label})
                clips.append({"tr": "f", "fx": "note", "s": round(t, 3), "in": 0, "out": 0.3, "dur": 3600, "name": "ข้อความค่อย ๆ ปรากฏ 0.3 วิ"})
                seg = done
            finals.append(seg)
    if bad:
        sys.exit(f'ไม่ตัดต่อให้: ฉาก {bad} ไม่เห็นหน้าตัวละครหลักชัดพอ เปลี่ยน media/start หรือใส่ who/x (ฉาก 2 ขึ้นไปที่ตั้งใจเป็นภาพสถานที่ ใส่ "no_face": true)')

    lst = job_dir / 'concat.txt'
    lst.write_text(''.join(f"file '{s.as_posix()}'\n" for s in finals), encoding='utf-8')
    out, final = FILES / f'{slug}.mp4', job_dir / 'final.mp4'
    cmd = ['ffmpeg', '-y', '-nostdin', '-f', 'concat', '-safe', '0', '-i', str(lst), '-i', str(voice)]
    shutil.copy(voice, FILES / f'{slug}-voice.mp3')
    audio = {"s": 0, "in": 0, "out": round(total, 3), "dur": round(total, 3)}
    clips.append({"tr": "a", "url": f"/files/{slug}-voice.mp3", "name": "เสียงพากย์ ElevenLabs", **audio})
    af = '[1:a]loudnorm=I=-14:TP=-1.5[a]'
    if job.get('music'):
        mp = (job_dir / job['music']).resolve()
        cmd += ['-stream_loop', '-1', '-i', str(mp)]
        af = ('[1:a]asplit[v1][v2];[2:a]volume=0.35[m];[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md];'
              '[v2][md]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5[a]')
        shutil.copy(mp, FILES / f'{slug}-music{mp.suffix}')
        clips.append({"tr": "a", "url": f"/files/{slug}-music{mp.suffix}", "name": "เพลงรอง (หรี่ตามเสียงพูด)", **audio})
    run([*cmd, '-filter_complex', af, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-ar', '48000', '-b:a', '192k',
         '-t', str(total), '-movflags', '+faststart', str(final)])
    shutil.copy(final, out)
    tl = {"ratio": "9:16", "fill": True, "render": f"/files/{out.name}", "clips": clips}
    (FILES / f'{slug}.timeline.json').write_text(json.dumps(tl, ensure_ascii=False, indent=1), encoding='utf-8')
    tiles = [f"[{k}:v]select='eq(n\\,{(s['b'] - s['a']) // 2})',scale=270:480[t{k}]" for k, s in enumerate(shots)]
    run(['ffmpeg', '-y', '-nostdin', *[x for f in finals for x in ('-i', str(f))], '-filter_complex',
         ';'.join(tiles) + ';' + ''.join(f'[t{k}]' for k in range(len(shots))) + f'hstack={len(shots)}[v]', '-map', '[v]', '-frames:v', '1', str(job_dir / 'check.png')])
    print(out, FILES / f'{slug}.timeline.json', f"เปิดดูก่อนส่ง: {job_dir / 'check.png'}", sep='\n')


def cmd_new(slug):
    d = HERE / 'jobs' / slug
    (d / 'media').mkdir(parents=True, exist_ok=True)
    j = d / 'job.json'
    if not j.exists():
        j.write_text(json.dumps(EXAMPLE, ensure_ascii=False, indent=2), encoding='utf-8')
    print(j)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    a = sys.argv[1:]
    if not a:
        sys.exit('ใช้: tu.py new <slug> | voice <job.json> [--yes] | render <job.json>')
    {'new': lambda: cmd_new(a[1]), 'voice': lambda: cmd_voice(a[1], '--yes' in a), 'render': lambda: cmd_render(a[1])}[a[0]]()
