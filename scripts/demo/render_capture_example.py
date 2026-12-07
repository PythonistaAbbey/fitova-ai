"""Render an instructional FITOVA capture example with an animated mannequin (no real person)."""
# Usage: python scripts/demo/render_capture_example.py out.mp4  (needs trimesh, opencv, pillow, ffmpeg, Inter font)
import math, subprocess, sys
import numpy as np, cv2, trimesh
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, SS = 1080, 1920, 30, 2
NAVY, MINT, GOLD, PEARL = (10, 20, 35), (100, 230, 206), (212, 175, 55), (248, 250, 252)
F = "/usr/share/fonts/opentype/inter/Inter-{}.otf"
def font(w, s): return ImageFont.truetype(F.format(w), s)

# ---------- mannequin (metres, y up, facing +z) ----------
def ell(r, c): m = trimesh.creation.icosphere(3); m.apply_scale(r); m.apply_translation(c); return m
def cap(a, b, r):
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d)
    m = trimesh.creation.capsule(height=L, radius=r, count=[24, 24])
    T = trimesh.geometry.align_vectors([0, 0, 1], d / L); m.apply_transform(T); m.apply_translation((a + b) / 2); return m
CLOTH_TOP, CLOTH_BOT, SKIN = (38, 52, 78), (70, 78, 92), (176, 150, 128)
parts = []
def add(m, col): parts.append((m, col))
add(ell([.078, .108, .095], [0, 1.585, 0]), SKIN)
add(ell([.018, .03, .03], [0, 1.575, .09]), SKIN)  # nose: shows which way the figure faces
add(cap([0, 1.43, -.01], [0, 1.53, 0], .052), SKIN)
add(ell([.165, .17, .105], [0, 1.30, 0]), CLOTH_TOP)
add(ell([.135, .14, .092], [0, 1.10, 0]), CLOTH_TOP)
add(ell([.17, .12, .105], [0, .93, -.005]), CLOTH_BOT)
for s in (-1, 1):
    sh = np.array([s * .185, 1.405, 0]); add(ell([.06, .055, .06], sh), CLOTH_TOP)
    ab = math.radians(25); d = np.array([s * math.sin(ab), -math.cos(ab), 0])
    el = sh + d * .29; wr = el + d * .25 + np.array([0, 0, .02])
    add(cap(sh, el, .046), CLOTH_TOP); add(cap(el, wr, .036), SKIN)
    add(ell([.028, .085, .045], wr + d * .08), SKIN)
    hip = np.array([s * .088, .88, 0]); kn = np.array([s * .085, .48, .01]); an = np.array([s * .08, .085, 0])
    add(cap(hip, kn, .078), CLOTH_BOT); add(cap(kn, an, .052), CLOTH_BOT)
    add(ell([.045, .035, .115], an + np.array([0, -.045, .05])), SKIN)
mesh_v, mesh_f, mesh_c = [], [], []
off = 0
for m, c in parts:
    mesh_v.append(m.vertices); mesh_f.append(m.faces + off); mesh_c += [c] * len(m.faces); off += len(m.vertices)
V0 = np.vstack(mesh_v); FACES = np.vstack(mesh_f); COLS = np.array(mesh_c, float)

# ---------- camera: phone 1x lens, portrait, 1.0 m high, 2.0 m away, level ----------
CAM = np.array([0, 1.0, 2.0]); FOV = math.radians(69); f = (H * SS / 2) / math.tan(FOV / 2)
def proj(P):
    rel = P - CAM; z = -rel[..., 2]
    return np.stack([W * SS / 2 + f * rel[..., 0] / z, H * SS / 2 - f * rel[..., 1] / z], -1), z
LIGHT = np.array([-.4, .6, .7]); LIGHT /= np.linalg.norm(LIGHT)
WALL_Z = -0.45

def background():
    img = np.zeros((H * SS, W * SS, 3), np.uint8); img[:] = (236, 239, 243)
    (fl, _), = [proj(np.array([[0, 0, WALL_Z]]))]
    y_floor = int(fl[0, 1]); img[y_floor:] = (214, 210, 204)
    for x in np.arange(-3, 3.01, .6):  # floor tile lines
        a, _ = proj(np.array([[x, 0, WALL_Z], [x, 0, 1.9]])); cv2.line(img, tuple(a[0].astype(int)), tuple(a[1].astype(int)), (196, 192, 186), 3, cv2.LINE_AA)
    for z in np.arange(WALL_Z, 1.9, .6):
        a, _ = proj(np.array([[-3, 0, z], [3, 0, z]])); cv2.line(img, tuple(a[0].astype(int)), tuple(a[1].astype(int)), (196, 192, 186), 3, cv2.LINE_AA)
    cv2.rectangle(img, (0, y_floor - 18), (W * SS, y_floor), (225, 228, 232), -1)  # skirting
    # soft shadow + tape cross on floor at the person's spot
    sh = np.zeros_like(img[..., 0], np.float32)
    c, _ = proj(np.array([[0, 0, 0]])); cv2.ellipse(sh, tuple(c[0].astype(int)), (330, 60), 0, 0, 360, 1, -1)
    sh = cv2.GaussianBlur(sh, (0, 0), 25)[..., None]; img = (img * (1 - .25 * sh)).astype(np.uint8)
    for a, b in (([-.18, 0, -.18], [.18, 0, .18]), ([-.18, 0, .18], [.18, 0, -.18])):
        p, _ = proj(np.array([a, b])); cv2.line(img, tuple(p[0].astype(int)), tuple(p[1].astype(int)), GOLD[::-1], 14, cv2.LINE_AA)
    return img
BG = background()

def render_body(yaw_deg):
    img = BG.copy(); t = math.radians(yaw_deg)
    R = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
    V = V0 @ R.T; tri = V[FACES]; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    cen = tri.mean(1); view = CAM - cen; vis = (n * view).sum(1) > 0
    shade = .45 + .6 * np.clip(n @ LIGHT, 0, 1)
    p2, z = proj(tri); depth = z.mean(1)
    order = np.argsort(-depth)
    for i in order:
        if not vis[i]: continue
        c = np.clip(COLS[i] * shade[i], 0, 255)
        cv2.fillConvexPoly(img, np.round(p2[i] * 4).astype(np.int32), (int(c[2]), int(c[1]), int(c[0])), cv2.LINE_AA, 2)
    return img

def to_pil(img_bgr_ss):
    small = cv2.resize(img_bgr_ss, (W, H), interpolation=cv2.INTER_AREA)
    return Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))

def pill(d, xy, text, fnt, fill=NAVY, fg=PEARL, pad=(34, 18), anchor="mm"):
    bb = d.textbbox(xy, text, font=fnt, anchor=anchor)
    d.rounded_rectangle((bb[0] - pad[0], bb[1] - pad[1], bb[2] + pad[0], bb[3] + pad[1]), radius=40, fill=fill)
    d.text(xy, text, font=fnt, fill=fg, anchor=anchor)

def overlay(im, caption, sub=None, step=None, covered=None, callouts=()):
    d = ImageDraw.Draw(im, "RGBA")
    d.rectangle((0, 0, W, 210), fill=NAVY + (235,))
    d.text((60, 62), "FITOVA", font=font("Bold", 46), fill=MINT)
    d.text((60, 125), "Example scan video", font=font("Medium", 34), fill=PEARL)
    if step: d.text((W - 60, 100), step, font=font("SemiBold", 34), fill=GOLD, anchor="rm")
    pill(d, (W // 2, 330), caption, font("Bold", 52))
    if sub: d.text((W // 2, 430), sub, font=font("Medium", 38), fill=NAVY, anchor="mm")
    for (x, y, tx, ty, text) in callouts:
        d.line((x, y, tx, ty), fill=GOLD, width=5); d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=GOLD)
        pill(d, (tx, ty), text, font("SemiBold", 34), fill=PEARL + (240,), fg=NAVY, pad=(22, 12))
    if covered is not None:  # coverage ring like the app's rotation tracker
        cx, cy, r = W - 150, 1640, 85
        d.ellipse((cx - r - 22, cy - r - 22, cx + r + 22, cy + r + 22), fill=NAVY + (220,))
        d.arc((cx - r, cy - r, cx + r, cy + r), 0, 360, fill=(60, 72, 92), width=18)
        if covered > 0: d.arc((cx - r, cy - r, cx + r, cy + r), -90, -90 + covered, fill=MINT, width=18)
        d.text((cx, cy), f"{int(covered / 3.6)}%", font=font("Bold", 36), fill=PEARL, anchor="mm")
    d.rectangle((0, H - 120, W, H), fill=NAVY + (235,))
    d.text((W // 2, H - 60), "Animated figure for illustration. Not a real person.", font=font("Medium", 32), fill=PEARL, anchor="mm")
    return im

def card(title, lines, footer=None):
    im = Image.new("RGB", (W, H), NAVY); d = ImageDraw.Draw(im)
    d.text((80, 200), "FITOVA", font=font("Bold", 64), fill=MINT)
    d.text((80, 290), "Perfect Fit. Anywhere.", font=font("Medium", 36), fill=GOLD)
    y = 470
    for t in title.split("\n"): d.text((80, y), t, font=font("Bold", 68), fill=PEARL); y += 86
    y += 50
    for ln in lines:
        mark, text = ln
        if not mark: d.rounded_rectangle((88, y + 18, 108, y + 38), 5, fill=MINT)
        if mark: d.ellipse((80, y + 8, 116, y + 44), fill=MINT); d.text((98, y + 26), mark, font=font("Bold", 26), fill=NAVY, anchor="mm")
        yy = y
        for i, part in enumerate(wrap(text, font("Medium", 40), W - 230)):
            d.text((150, yy), part, font=font("Medium", 40), fill=PEARL); yy += 54
        y = yy + 34
    if footer: d.text((W // 2, H - 140), footer, font=font("Medium", 32), fill=(160, 170, 185), anchor="mm")
    return im

def wrap(text, fnt, width):
    words, out, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if fnt.getlength(t) > width and cur: out.append(cur); cur = w
        else: cur = t
    return out + [cur]

def setup_card():
    im = card("Set up the phone", [])
    d = ImageDraw.Draw(im)
    # side view diagram
    y0 = 1350; wx = 150
    d.line((wx, 650, wx, y0), fill=(200, 205, 215), width=10); d.text((wx - 20, 640), "Plain wall", font=font("SemiBold", 34), fill=PEARL, anchor="rb" if False else "lb")
    d.line((wx, y0, W - 80, y0), fill=(200, 205, 215), width=6)
    px = wx + 90  # person, 30 cm from wall
    d.ellipse((px - 28, 760, px + 28, 820), fill=(150, 160, 178)); d.rounded_rectangle((px - 34, 825, px + 34, 1090), 20, fill=(150, 160, 178))
    d.rounded_rectangle((px - 26, 1085, px + 26, y0), 14, fill=(120, 130, 148))
    d.text((px, y0 + 30), "X on floor", font=font("SemiBold", 30), fill=GOLD, anchor="mt")
    tx = W - 200  # tripod + phone at waist height
    d.line((tx, 1010, tx - 60, y0), fill=PEARL, width=6); d.line((tx, 1010, tx + 60, y0), fill=PEARL, width=6); d.line((tx, 1010, tx, y0), fill=PEARL, width=6)
    d.rounded_rectangle((tx - 22, 900, tx + 22, 1010), 10, fill=MINT)
    d.text((tx, 860), "Phone upright", font=font("SemiBold", 30), fill=MINT, anchor="mb")
    d.line((tx + 110, 960, tx + 110, y0), fill=GOLD, width=4); d.text((tx + 125, 1150), "1 m", font=font("Bold", 34), fill=GOLD, anchor="lm")
    d.line((px + 60, y0 + 110, tx, y0 + 110), fill=GOLD, width=4)
    for x in (px + 60, tx): d.line((x, y0 + 90, x, y0 + 130), fill=GOLD, width=4)
    d.text(((px + tx) // 2, y0 + 150), "about 2 m", font=font("Bold", 40), fill=GOLD, anchor="mt")
    tips = ["Tripod, or propped firmly. Nobody holds the phone.", "Main camera at 1x, MP4, 1080p.", "Whole body on screen, head to feet."]
    y = y0 + 260
    for t in tips: d.text((80, y), "•  " + t, font=font("Medium", 38), fill=PEARL); y += 62
    return im

# ---------- timeline ----------
frames_out = []
def hold(im, sec):
    for _ in range(int(sec * FPS)): frames_out.append(im)

proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium", "-movflags", "+faststart",
                         sys.argv[1]], stdin=subprocess.PIPE)
def emit(im, n=1):
    b = np.asarray(im, np.uint8).tobytes()
    for _ in range(n): proc.stdin.write(b)

emit(card("How to record\nyour scan video", [("1", "Set up the phone"), ("2", "Stand on the spot in the right pose"), ("3", "Turn slowly through one full circle"), ("4", "Check and send the original file")],
          footer="Example video. The figure is animated, not a real person."), 5 * FPS)
emit(setup_card(), 7 * FPS)
emit(card("What to wear", [("", "Fitted clothes, darker than the wall."), ("", "Men: fitted T-shirt and fitted trousers or shorts."),
                           ("", "Women: fitted long-sleeve top and leggings or fitted trousers. A fitted hijab is welcome; tuck in loose ends."),
                           ("", "Barefoot, hair tied back. No jacket, belt, bag or watch."),
                           ("", "Skirt, abaya or loose trousers? Lengths still scan; hips and legs need a tape measure.")]), 7 * FPS)

front = render_body(0)
def S(p):  # scene coords (metres) -> output pixel
    q, _ = proj(np.array([p])); return q[0] / SS
hd = S([0, 1.70, 0]); ft = S([0, 0, .05]); lh = S([-.40, .95, 0]); lf = S([-.09, .03, .1]); rf = S([.09, .03, .1])
callouts = [(lh[0] + 40, lh[1], 230, 1000, "Arms slightly out"), ((lf[0] + rf[0]) / 2, lf[1] - 10, W // 2, 1540, "Feet about 15 cm apart")]
emit(overlay(to_pil(front), "Stand on the X", "Arms slightly away from your body", step="Pose", callouts=callouts), 5 * FPS)

# turn: pause 2 s at front, left side, back, right side, front; 4 s per quarter turn
names = {0: "Front", 90: "Side", 180: "Back", 270: "Other side", 360: "Front again"}
covered = 0.0
cache = {}
def body(a):
    k = round(a * 2) / 2
    if k not in cache: cache[k] = to_pil(render_body(k))
    return cache[k]
for q in range(4):
    a0 = q * 90
    for i in range(2 * FPS):
        emit(overlay(body(a0 % 360).copy(), f"{names[a0]}: pause 2 seconds", "Keep still, arms slightly out", step="Turn", covered=covered))
    n = 4 * FPS
    for i in range(n):
        s = (1 - math.cos(math.pi * (i + 1) / n)) / 2  # ease in/out
        a = a0 + 90 * s; covered = max(covered, a)
        emit(overlay(body(a % 360).copy(), "Turn slowly on the spot", "Small steps. Stay on the X.", step="Turn", covered=covered))
for i in range(2 * FPS):
    emit(overlay(body(0).copy(), "Full circle done", "Stop the recording", step="Done", covered=360))

emit(card("Before you send", [("", "Phone was not held by hand."), ("", "Plain wall, nobody else in the picture."), ("", "Head and feet visible the whole time."),
                              ("", "Full circle on the same spot."), ("", "Record twice: step off the X and back on between takes."),
                              ("", "Send the original MP4 through Google Drive, or as a Document on WhatsApp.")],
          footer="fitovaai.com"), 7 * FPS)
proc.stdin.close(); proc.wait()
print("done", proc.returncode)
