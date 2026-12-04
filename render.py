import os, sys, json, subprocess, urllib.request, random, re
KEY = os.environ["PIXABAY_KEY"]
RECITER = os.environ.get("RECITER", "ar.alafasy")
RNAME = {"ar.alafasy": "مشاري العفاسي"}.get(RECITER, "")
# (surah, first ayah, last ayah, background query)
PASSAGES = [(1,1,7,"clouds sky"),(94,1,8,"sunrise nature"),(93,1,11,"light sky"),(55,1,13,"river nature"),
 (112,1,4,"mountains"),(108,1,3,"sea waves"),(103,1,3,"sunset"),(2,255,255,"stars night"),(36,1,12,"forest"),(67,1,4,"galaxy")]
AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
def ar(n): return str(n).translate(AR)
def get(url, binary=False):
    r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
    return r if binary else json.loads(r)
def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"
def main(idx, out="out.mp4"):
    s, a, b, q = PASSAGES[idx % len(PASSAGES)]
    ayahs = []
    for n in range(a, b + 1):
        d = get(f"https://api.alquran.cloud/v1/ayah/{s}:{n}/{RECITER}")["data"]
        txt = d["text"].lstrip("\ufeff")
        open(f"a{n}.mp3", "wb").write(get(d["audio"], True))
        dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f"a{n}.mp3"]))
        ayahs.append((txt, dur, n)); sname = d["surah"]["name"]
    open("list.txt", "w").write("".join(f"file 'a{n}.mp3'\n" for _, _, n in ayahs))
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c:a", "aac", "-b:a", "160k", "voice.m4a"])
    total = sum(d for _, d, _ in ayahs) + 0.8
    v = get(f"https://pixabay.com/api/videos/?key={KEY}&q={q.replace(' ', '+')}&per_page=20&safesearch=true")
    h = random.choice(v["hits"]); vu = h["videos"].get("small", h["videos"]["tiny"])["url"]
    open("bg.mp4", "wb").write(get(vu, True))
    ev = []; t = 0.3
    for txt, d, n in ayahs:
        ev.append(f"Dialogue: 0,{ass_time(t)},{ass_time(t+d)},Q,,0,0,0,,{{\\fad(200,200)}}{txt}\u200f \u200f﴿{ar(n)}﴾\u200f")
        t += d
    ev.append(f"Dialogue: 0,{ass_time(0)},{ass_time(total)},T,,0,0,0,,{sname}")
    open("subs.ass", "w").write("""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Q,Noto Naskh Arabic,104,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,5,2,5,80,80,0,1
Style: T,Noto Naskh Arabic,110,&H0066D9FF,&H000000FF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,5,2,8,60,60,200,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
""" + "\n".join(ev) + "\n")
    vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=brightness=-0.08,subtitles=subs.ass"
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", "bg.mp4", "-i", "voice.m4a", "-t", f"{total:.2f}",
        "-vf", vf, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out])
    title = f"{sname} - تلاوة خاشعة" + (f" بصوت {RNAME}" if RNAME else "") + " #shorts"
    desc = (f"{sname} من الآية {ar(a)} إلى {ar(b)}" + (f" بصوت {RNAME}" if RNAME else "") + "\n\nاشترك في قناة نور الإسلام ليصلك جديد كل يوم.\n\n"
            "#القرآن_الكريم #تلاوة #نور_الإسلام #قرآن #shorts")
    json.dump({"title": title, "description": desc, "tags": ["القرآن الكريم", "تلاوة", "قرآن", "نور الإسلام", sname.replace("سُورَةُ ", "")],
               "surah": sname, "from": a, "to": b, "bg": h["pageURL"], "duration": total}, open("meta.json", "w"), ensure_ascii=False, indent=1)
    print(title, total, h["pageURL"])
main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
