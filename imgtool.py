"""Aviorio image tool. Free, open-source models only, CPU is fine.
  imgtool.py fetch   plan.json SRC         download every image in the plan
  imgtool.py audit   SRC OUT               metrics + near-duplicate groups + numbered contact sheet
  imgtool.py process plan.json SRC OUT     run each image's action, write final files + preview.jpg
                                           + review_grid.jpg of every image with its call (mode "grid" makes only that)
Actions: keep | cut | studio | studio_brand | upscale | detext | cream | cream_chart | cream_white | cream_flat | cream_flood, joined with + (e.g. detext+upscale)
Models (all commercial-use licenses): BiRefNet-general via rembg (MIT), Real-ESRGAN x2plus and x4plus (BSD-3),
LaMa big-lama (Apache-2.0), RapidOCR (Apache-2.0)."""
import sys, os, json, time, glob, urllib.request
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MODELS = os.environ.get('MODELS', os.path.expanduser('~/models'))
ESRGAN = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth'
ESRGAN4 = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth'
LAMA = 'https://github.com/enesmsahin/simple-lama-inpainting/releases/download/v0.1.0/big-lama.pt'
SIZE = 2000  # output canvas for studio heroes, above Google's 1500 px advice

def model(url):
    os.makedirs(MODELS, exist_ok=True); p = os.path.join(MODELS, url.rsplit('/', 1)[1])
    if not os.path.exists(p): urllib.request.urlretrieve(url, p)
    return p

def font(n):
    for f in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']:
        if os.path.exists(f): return ImageFont.truetype(f, n)
    return ImageFont.load_default()

def load(path): return Image.open(path).convert('RGB')

def find(src, key):
    m = glob.glob(os.path.join(src, key + '.*')); return m[0] if m else None

# ---------- audit ----------
def sharpness(im):
    import cv2
    g = np.asarray(im.convert('L').resize((512, 512)), np.float32)
    return float(cv2.Laplacian(g, cv2.CV_32F).var())

def dhash(im, n=16):
    a = np.asarray(im.convert('L').resize((n + 1, n)), np.int16)
    return (a[:, 1:] > a[:, :-1]).flatten()

def white_border(im):
    a = np.asarray(im.resize((200, 200)), np.int16)
    edge = np.concatenate([a[:6].reshape(-1, 3), a[-6:].reshape(-1, 3), a[:, :6].reshape(-1, 3), a[:, -6:].reshape(-1, 3)])
    return float((edge.min(1) > 235).mean())

def blown_colour(im):
    # share of pixels that are both very saturated and bright: a sign the light glow was painted in
    h = np.asarray(im.convert('RGB').resize((512, 512)).convert('HSV')) / 255.0
    return float(((h[..., 1] > 0.75) & (h[..., 2] > 0.6)).mean())

def audit(src, out):
    from rapidocr_onnxruntime import RapidOCR
    ocr = RapidOCR(); os.makedirs(out, exist_ok=True)
    files = sorted(f for f in glob.glob(os.path.join(src, '*')) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')))
    rows, hashes = [], []
    for f in files:
        im = load(f); r, _ = ocr(np.asarray(im.resize((min(im.width, 1000), int(im.height * min(im.width, 1000) / im.width))))[:, :, ::-1])
        words = [t for _, t, _ in (r or [])]
        rows.append({'key': os.path.splitext(os.path.basename(f))[0], 'w': im.width, 'h': im.height,
                     'sharpness': round(sharpness(im)), 'white_border': round(white_border(im), 2), 'blown': round(blown_colour(im), 2),
                     'text_boxes': len(words), 'text': ' | '.join(words)[:160]})
        hashes.append(dhash(im))
    group = list(range(len(rows)))
    for i in range(len(rows)):
        for j in range(i):
            if (hashes[i] != hashes[j]).sum() <= 40: group[i] = group[j]; break
    for i, r in enumerate(rows): r['dup_group'] = group[i]
    json.dump(rows, open(os.path.join(out, 'audit.json'), 'w'), indent=1)
    T, cols = 320, 5; n = len(rows); sheet = Image.new('RGB', (cols * T, ((n + cols - 1) // cols) * (T + 46)), 'white')
    d = ImageDraw.Draw(sheet); F = font(16)
    for i, f in enumerate(files):
        im = load(f); im.thumbnail((T - 8, T - 8)); x, y = (i % cols) * T, (i // cols) * (T + 46)
        sheet.paste(im, (x + (T - im.width) // 2, y + 4)); r = rows[i]
        d.text((x + 6, y + T), f"#{i+1} {r['key'][:14]} {r['w']}px", fill='black', font=F)
        d.text((x + 6, y + T + 20), f"sharp {r['sharpness']} dup {r['dup_group']+1} txt {r['text_boxes']} blown {r['blown']}", fill='black', font=F)
    sheet.save(os.path.join(out, 'contact_sheet.jpg'), quality=85)
    print(json.dumps(rows, indent=1))

# ---------- actions ----------
_rembg = None
def studio(im, top=(250, 249, 247), bottom=(232, 229, 225), lit=False, keep_white=False):
    global _rembg
    from rembg import remove, new_session
    _rembg = _rembg or new_session('birefnet-general')
    cut = remove(im, session=_rembg, post_process_mask=True); cut = cut.crop(cut.getbbox())
    s = (SIZE * 0.80) / max(cut.size); cut = cut.resize((round(cut.width * s), round(cut.height * s)), Image.LANCZOS)
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]; t = (yy / SIZE)[:, :, None]
    bg = np.array(top) * (1 - t) + np.array(bottom) * t
    r = np.sqrt(((xx - SIZE / 2) / (SIZE * .75)) ** 2 + ((yy - SIZE * .42) / (SIZE * .75)) ** 2)
    bg = bg * (1 - 0.06 * np.clip(r, 0, 1)[:, :, None])
    x = (SIZE - cut.width) // 2; y = int(SIZE * 0.88) - cut.height
    cut.putalpha(cut.getchannel('A').filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.6)))  # trims the light halo the old background leaves
    a = np.asarray(cut)[:, :, 3] / 255.0; low = np.full(cut.width, -1)
    for j in range(cut.width):
        r = np.where(a[:, j] > .5)[0]
        if len(r): low[j] = r.max()
    keep = low >= low.max() - cut.height * .10  # only the parts that rest on the floor cast a contact shadow
    def floor_shadow(h, blur, k):
        m = np.zeros((SIZE, SIZE))
        for j in np.where(keep & (low >= 0))[0]:
            y0 = y + low[j] - 2; m[max(y0, 0):min(y0 + h, SIZE), x + j] = 1
        m = np.asarray(Image.fromarray((m * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(blur))) / 255.0
        return np.clip(k * m / max(m.max(), 1e-6), 0, k)
    sh = 1 - (1 - floor_shadow(6, 5, .55)) * (1 - floor_shadow(28, 30, .30))  # tight contact line plus a soft spread
    bg = bg * (1 - sh)[:, :, None]
    reg = bg[y:y + cut.height, x:x + cut.width]; px = np.asarray(cut)[:, :, :3].astype(float)
    lum = px.mean(2, keepdims=True); w = np.clip((lum - 228) / 14, 0, 1) * (0 if lit or keep_white else .95)  # clear glass shows the backdrop, not the old white. A lit shade keeps its own glow. keep_white: a white product (towel, rug, warmer) stays white
    px = px * (1 - w) + px * (reg / 255.0) * w
    solid = Image.fromarray((a > .98).astype('uint8') * 255).filter(ImageFilter.MinFilter(7))
    rim = (a > 0) & (np.asarray(solid) == 0)  # a 3 px band along the outline
    px[rim] = np.minimum(px[rim], reg[rim] * .85)  # no light speckle left from the old white background
    bg[y:y + cut.height, x:x + cut.width] = reg * (1 - a[:, :, None]) + px * a[:, :, None]
    return Image.fromarray(np.clip(bg, 0, 255).astype('uint8'))

CREAM = ((243, 235, 219), (218, 201, 173))  # Aviorio cream, top to bottom
def cream(im, product=True):
    """Swap a plain white or grey background for Aviorio cream, keeping the photo, its shadows and any drawing.
    Nothing is regenerated: each background pixel keeps its own shading, only the colour changes (Aahil, Nov 30).
    product=True protects the product with a BiRefNet mask, product='chart' protects the product in a size chart
    that shows a real photo, product=False recolours a pure line drawing as a whole."""
    px = np.asarray(im).astype(float); H, W = px.shape[:2]; b = max(4, min(H, W) // 50)
    ring = np.concatenate([px[:b].reshape(-1, 3), px[-b:].reshape(-1, 3), px[:, :b].reshape(-1, 3), px[:, -b:].reshape(-1, 3)])
    ref = np.median(ring, 0)  # the old background colour, read from the edges
    t = np.linspace(0, 1, H)[:, None, None]; target = np.array(CREAM[0]) * (1 - t) + np.array(CREAM[1]) * t
    lum = px.mean(2, keepdims=True); sat = (px.max(2, keepdims=True) - px.min(2, keepdims=True)) / np.maximum(px.max(2, keepdims=True), 1)
    w = np.clip((lum - 90) / 80, 0, 1) * np.clip((0.16 - sat) / 0.08, 0, 1)  # light, colourless pixels only: background and its shadows
    if product:
        global _rembg
        from rembg import remove, new_session
        _rembg = _rembg or new_session('birefnet-general')
        a = np.asarray(remove(im, session=_rembg, only_mask=True)).astype(float) / 255.0
    if product is True:
        w = w * (1 - a[:, :, None])
    elif product == 'white':
        # A white or pale product on a white backdrop (towel warmer, white rug): never recolour inside the product mask,
        # recolour a thin ring around it only where it is still the old pure background (so no white halo),
        # and recolour only light areas joined to the image edge (Aahil, Nov 30: cream on white products too, without tinting the product).
        import cv2
        core = (a > 0.5).astype(np.uint8)
        k = max(5, min(H, W) // 150) | 1
        zone = cv2.dilate(core, np.ones((k, k), np.uint8))
        near = np.clip((lum[:, :, 0] - (ref.mean() - 14)) / 8, 0, 1)
        allow = np.where(core > 0, 0.0, np.where(zone > 0, near, 1.0))
        allow = cv2.GaussianBlur(allow, (0, 0), 0.8 * max(1, min(H, W) / 800)) * (1 - core)
        w = w * allow[:, :, None]
        bg = (w[:, :, 0] > 0.5).astype(np.uint8)
        n, lab = cv2.connectedComponents(bg, connectivity=4)
        edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        keep = cv2.dilate(np.isin(lab, edge[edge > 0]).astype(np.uint8), np.ones((3, 3), np.uint8))
        keep = cv2.GaussianBlur(keep.astype(float), (0, 0), 1.0)
        w = w * keep[:, :, None]
    elif product == 'chart':
        # A size chart that shows a real product photo: recolour only the background, never the product's own white or light parts
        # (Aahil, Nov 30: a white globe and a white shade turned cream). Protect the largest object the mask
        # finds (the product, not the text), and only recolour light areas connected to the image edge.
        import cv2
        n, lab, stats, _ = cv2.connectedComponentsWithStats((a > 0.5).astype(np.uint8), connectivity=8)
        if n > 1:
            big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            prod = cv2.dilate((lab == big).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(float)
            w = w * (1 - prod[:, :, None])
        bg = (w[:, :, 0] > 0.5).astype(np.uint8)
        n, lab = cv2.connectedComponents(bg, connectivity=4)
        edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
        keep = np.isin(lab, edge[edge > 0]).astype(np.uint8)
        keep = cv2.dilate(keep, np.ones((5, 5), np.uint8)).astype(float)
        w = w * keep[:, :, None]
    shade = np.clip(px / np.maximum(ref, 1), 0, 1.02)  # 1 on clean background, lower in shadows and lines
    out = px * (1 - w) + shade * target * w
    return Image.fromarray(np.clip(out, 0, 255).astype('uint8'))

def cream_wall(im):
    """A plain wall with a colour of its own (beige, tan) behind a product: cream() skips it because the wall is too
    saturated and leaves patches. Recolour everything outside the product mask to cream, keeping the wall's brightness
    so a lamp's glow and soft shadows stay (Aahil, Dec 14: tiered pendant lit photo on a beige wall should be cream).
    Only for a plain wall with no props: the mask treats anything that isn't the product as background."""
    global _rembg
    from rembg import remove, new_session
    _rembg = _rembg or new_session('birefnet-general')
    px = np.asarray(im.convert('RGB')).astype(float); H, W = px.shape[:2]; b = max(4, min(H, W) // 50)
    a = np.asarray(remove(im, session=_rembg, only_mask=True)).astype(float) / 255.0
    lum = px.mean(2)
    ref = np.median(np.concatenate([lum[:b].ravel(), lum[-b:].ravel(), lum[:, :b].ravel(), lum[:, -b:].ravel()]))
    t = np.linspace(0, 1, H)[:, None, None]; target = np.array(CREAM[0]) * (1 - t) + np.array(CREAM[1]) * t
    shade = np.clip(lum / max(ref, 1), 0, 1.15)[:, :, None]; w = (1 - a)[:, :, None]
    return Image.fromarray(np.clip(px * (1 - w) + np.clip(shade * target, 0, 255) * w, 0, 255).astype('uint8'))

_esr = {}
def cream_flood(im, tol=6):
    """Recolour only the old pure background joined to the image edge, with no product mask, so a white product with
    its own shading or outline keeps its white and no box is left around it (Aahil, Dec 12, candle warmer size chart,
    where cream_chart and cream_white both left a white box). Small light specks by text and lines go cream too."""
    import cv2
    px = np.asarray(im.convert('RGB')).astype(float); H, W = px.shape[:2]; b = max(4, min(H, W) // 50)
    ring = np.concatenate([px[:b].reshape(-1, 3), px[-b:].reshape(-1, 3), px[:, :b].reshape(-1, 3), px[:, -b:].reshape(-1, 3)])
    ref = np.median(ring, 0); lum = px.mean(2)
    sat = (px.max(2) - px.min(2)) / np.maximum(px.max(2), 1)
    cand = ((lum >= ref.mean() - tol) & (sat < 0.06)).astype(np.uint8)
    n, lab = cv2.connectedComponents(cand, connectivity=4)
    edge = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    bg = np.isin(lab, edge[edge > 0]).astype(np.uint8)
    bg = cv2.morphologyEx(bg, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    rest = ((lum >= ref.mean() - 45) & (sat < 0.12) & (bg == 0)).astype(np.uint8)  # JPEG specks by text, never a large area
    n, lab, st, _ = cv2.connectedComponentsWithStats(rest, connectivity=8)
    small = np.where(st[:, cv2.CC_STAT_AREA] < 0.0015 * H * W)[0]; small = small[small > 0]
    near = cv2.dilate(bg, np.ones((5, 5), np.uint8))
    bg = np.maximum(bg, (np.isin(lab, small) & (near > 0)).astype(np.uint8))
    w = cv2.GaussianBlur(bg.astype(float), (0, 0), 0.8 * max(1, min(H, W) / 800))[:, :, None]
    t = np.linspace(0, 1, H)[:, None, None]; target = np.array(CREAM[0]) * (1 - t) + np.array(CREAM[1]) * t
    shade = np.clip(px / np.maximum(ref, 1), 0, 1.02)
    return Image.fromarray(np.clip(px * (1 - w) + shade * target * w, 0, 255).astype('uint8'))

def dehalo(im, min_area=0.002):
    """After cream: a white glow or cut-out rim the product mask kept (a framed lantern's outline in a size chart) is left as
    a pure white strip. Recolour each near-white patch bigger than min_area of the image that touches the cream background.
    Opt-in per photo, never on a white product, and check clear glass after (it tinted a white glass sleeve on a
    lantern product shot, fine on the size chart) (Aahil, Dec 13, framed solar lantern chart)."""
    import cv2
    px = np.asarray(im.convert('RGB')).astype(float); H, W = px.shape[:2]
    m = ((px.min(2) > 236) & ((px.max(2) - px.min(2)) < 14)).astype(np.uint8)
    t = np.linspace(0, 1, H)[:, None, None]; target = np.array(CREAM[0]) * (1 - t) + np.array(CREAM[1]) * t
    creamish = (np.abs(px - target).max(2) < 18).astype(np.uint8)
    near = cv2.dilate(creamish, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    big = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= min_area * H * W and (near[lab == i] > 0).any()]
    halo = np.isin(lab, big).astype(np.uint8)
    halo = cv2.dilate(halo, np.ones((3, 3), np.uint8))
    w = cv2.GaussianBlur(halo.astype(float), (0, 0), 1.0)[:, :, None]
    shade = np.clip(px / 255.0, 0, 1.02)
    return Image.fromarray(np.clip(px * (1 - w) + shade * target * w, 0, 255).astype('uint8'))

def product_mask_mirror(im, box):
    """Mask of a left-right symmetric product inside box (current pixels): its clearly visible outline joined with
    that outline mirrored, so a side washed out by a reflection keeps its real shape (Aahil, Dec 12, white pendant)."""
    import cv2
    px = np.asarray(im.convert('RGB')).astype(float); H, W = px.shape[:2]; s = max(1, min(H, W) / 800)
    L = cv2.GaussianBlur(px.mean(2), (0, 0), 1.0 * s); b = max(4, min(H, W) // 50)
    ref = np.median(np.concatenate([L[:b].ravel(), L[-b:].ravel(), L[:, :b].ravel(), L[:, -b:].ravel()]))
    x0, y0, x1, y1 = box; fg = np.zeros((H, W), np.uint8)
    fg[y0:y1, x0:x1] = (np.abs(L[y0:y1, x0:x1] - ref) > 8)
    k = int(5 * s) | 1; fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8); fg = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    ff = fg.copy(); cv2.floodFill(ff, np.zeros((H + 2, W + 2), np.uint8), (0, 0), 1); fg = fg | (1 - ff)
    ys, xs = np.nonzero(fg)
    mids = []  # the axis comes from rows where both sides of the product stand out clearly from the background
    for y in np.unique(ys):
        row = np.nonzero(fg[y])[0]; l, r = row.min(), row.max(); d = int(2 * s)
        if r - l > 4 * d and abs(L[y, l + d] - ref) > 30 and abs(L[y, r - d] - ref) > 30: mids.append((l + r) / 2)
    best = (len(mids), float(np.median(mids)) if mids else (xs.min() + xs.max()) / 2)
    ax = best[1]; xx = np.round(2 * ax - xs).astype(int); ok = (xx >= 0) & (xx < W)
    full = fg.copy(); full[ys[ok], xx[ok]] = 1
    k = int(7 * s) | 1; full = cv2.morphologyEx(full, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    return (cv2.GaussianBlur(full.astype(float), (0, 0), 2 * s) > 0.5).astype(np.uint8)

def cream_mirror(im, box):
    """The whole light background to cream (soft white patches included), with the product kept exactly as in the
    photo inside its mirrored outline. cream_flood left white streaks on the pendant chart's soft background (Dec 12)."""
    import cv2
    m = product_mask_mirror(im, box); s = max(1, min(im.size) / 800)
    m = cv2.erode(m, np.ones((int(3 * s) | 1,) * 2, np.uint8))  # no white rim of the old background around the product
    w = cv2.GaussianBlur(m.astype(float), (0, 0), 1.0 * s)[:, :, None]
    out = np.asarray(cream(im.convert('RGB'), product=False)).astype(float) * (1 - w) + np.asarray(im.convert('RGB')).astype(float) * w
    return Image.fromarray(np.clip(out, 0, 255).astype('uint8'))

def guessed_edge(before, after, thr=6):
    """Longest stretch of the kept product's outline where the photo before cream shows no edge at all (white on
    white), as a share of the short side, and its box. Cream that ate into a washed-out part of a white product
    leaves one (Aahil, Dec 12: the pendant chart's shade looked cut off). Over 0.05 means look at it at 2x."""
    import cv2
    b = np.asarray(before.convert('RGB')).astype(float); a = np.asarray(after.convert('RGB')).astype(float)
    H, W = b.shape[:2]; s = max(1, min(H, W) / 800); L = b.mean(2); r = max(4, min(H, W) // 50)
    ref = np.median(np.concatenate([L[:r].ravel(), L[-r:].ravel(), L[:, :r].ravel(), L[:, -r:].ravel()]))
    kept = 1 - cv2.morphologyEx((np.abs(a - b).mean(2) > thr).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    edge = cv2.morphologyEx(kept, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) & kept
    Lb = cv2.GaussianBlur(L, (0, 0), 1.5 * s)
    g = np.hypot(cv2.Sobel(Lb, cv2.CV_64F, 1, 0, ksize=3), cv2.Sobel(Lb, cv2.CV_64F, 0, 1, ksize=3)) / 8
    k = int(3 * s) | 1; gmax = cv2.dilate(g, np.ones((k, k), np.uint8))
    bad = cv2.dilate(((edge > 0) & (gmax < 2.5) & (Lb > ref - 12)).astype(np.uint8), np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(bad, 8)
    if n < 2: return 0.0, None
    i = 1 + np.argmax(np.maximum(st[1:, cv2.CC_STAT_WIDTH], st[1:, cv2.CC_STAT_HEIGHT]))
    return round(float(max(st[i, cv2.CC_STAT_WIDTH], st[i, cv2.CC_STAT_HEIGHT]) / min(H, W)), 3), [int(v) for v in st[i, :4]]

def upscale(im):
    """Free AI upscale. Short side under 800 px: 4x. Under 1500 px: 2x. Otherwise unchanged."""
    import torch; from spandrel import ModelLoader
    short = min(im.size)
    if short >= 1500: return im
    k = 4 if short < 800 else 2
    if k not in _esr: _esr[k] = ModelLoader().load_from_file(model(ESRGAN4 if k == 4 else ESRGAN)).eval()
    net = _esr[k]
    x = torch.from_numpy(np.asarray(im, np.float32) / 255).permute(2, 0, 1)[None]
    H, W = x.shape[2:]; out = torch.zeros(1, 3, H * k, W * k); T, p = 200, 10
    with torch.no_grad():
        for y0 in range(0, H, T):
            for x0 in range(0, W, T):
                ya, xa, yb, xb = max(0, y0 - p), max(0, x0 - p), min(H, y0 + T + p), min(W, x0 + T + p)
                o = net(x[:, :, ya:yb, xa:xb]); h, w = min(T, H - y0), min(T, W - x0)
                out[:, :, y0 * k:(y0 + h) * k, x0 * k:(x0 + w) * k] = o[:, :, (y0 - ya) * k:(y0 - ya + h) * k, (x0 - xa) * k:(x0 - xa + w) * k]
    res = Image.fromarray((out[0].clamp(0, 1).permute(1, 2, 0).numpy() * 255).round().astype('uint8'))
    if max(res.size) > 3000: res.thumbnail((3000, 3000), Image.LANCZOS)
    return res

_ocr = _lama = None
def detext(im, boxes=None, clear=None):
    """Remove text found by OCR. boxes: optional [[x0,y0,x1,y1],...] to limit removal to those areas.
    clear: boxes filled in whole, text or not (a label cut off at the photo's edge, with its pointer line)."""
    global _ocr, _lama
    import cv2, torch; from rapidocr_onnxruntime import RapidOCR
    _ocr = _ocr or RapidOCR(); r, _ = _ocr(np.asarray(im)[:, :, ::-1])
    mask = np.zeros((im.height, im.width), np.uint8)
    for box, txt, _c in (r or []):
        b = np.array(box, np.int32); cx, cy = b[:, 0].mean(), b[:, 1].mean()
        if boxes and not any(x0 <= cx <= x1 and y0 <= cy <= y1 for x0, y0, x1, y1 in boxes): continue
        cv2.fillPoly(mask, [b], 255); print('  removing text:', txt)
    for x0, y0, x1, y1 in (boxes or []):  # faint watermarks OCR misses: clear the whole marked box
        if not mask[y0:y1, x0:x1].any(): mask[y0:y1, x0:x1] = 255; print('  removing marked box', [x0, y0, x1, y1])
    for x0, y0, x1, y1 in (clear or []): mask[y0:y1, x0:x1] = 255; print('  clearing box', [x0, y0, x1, y1])
    if not mask.any(): return im
    mask = cv2.dilate(mask, np.ones((9, 9), np.uint8))
    _lama = _lama or torch.jit.load(model(LAMA), map_location='cpu').eval()
    full = np.asarray(im.convert('RGB')).copy(); ys, xs = np.nonzero(mask); m = 256
    # Big photos: inpaint only the area round the text (with a margin for context), so a 2048 px photo
    # does not run the GitHub runner out of memory (Dec 13, corner floor lamp watermark)
    Y0, Y1 = max(0, ys.min() - m), min(im.height, ys.max() + 1 + m); X0, X1 = max(0, xs.min() - m), min(im.width, xs.max() + 1 + m)
    crop, cmask = full[Y0:Y1, X0:X1], mask[Y0:Y1, X0:X1]
    H, W = crop.shape[:2]; ph, pw = (8 - H % 8) % 8, (8 - W % 8) % 8
    img = np.pad(crop.astype(np.float32) / 255, ((0, ph), (0, pw), (0, 0)), mode='reflect')
    mk = np.pad((cmask > 0).astype(np.float32), ((0, ph), (0, pw)), mode='reflect')  # the padding mirrors the photo, so it must mirror the mask too, or removed text comes back from the edge
    with torch.no_grad(): o = _lama(torch.from_numpy(img).permute(2, 0, 1)[None], torch.from_numpy(mk)[None, None])
    out = (o[0].permute(1, 2, 0).numpy()[:H, :W] * 255).clip(0, 255).astype('uint8')
    full[Y0:Y1, X0:X1] = np.where(cmask[:, :, None] > 0, out, crop)  # only the masked pixels change
    return Image.fromarray(full)

def zoom(before, after, path, key):
    """Side by side close-up of the busiest part of the photo, the way a shopper sees it when zooming:
    left is the current photo enlarged as a browser would, right is the new one at the same spot."""
    import cv2
    g = cv2.Laplacian(np.asarray(before.convert('L'), np.float32), cv2.CV_32F) ** 2
    c = max(64, min(before.size) // 4); best, bx, by = -1, 0, 0
    for y in range(0, before.height - c + 1, c // 2):
        for x in range(0, before.width - c + 1, c // 2):
            v = g[y:y + c, x:x + c].mean()
            if v > best: best, bx, by = v, x, y
    k = after.width / before.width; S = 640
    a = before.crop((bx, by, bx + c, by + c)).resize((S, S), Image.BICUBIC)
    b = after.crop((round(bx * k), round(by * k), round((bx + c) * k), round((by + c) * k))).resize((S, S), Image.LANCZOS)
    sheet = Image.new('RGB', (2 * S + 30, S + 60), 'white'); d = ImageDraw.Draw(sheet); F = font(24)
    d.text((10, 14), f"{key} now ({before.width}px), zoomed", fill='black', font=F)
    d.text((S + 20, 14), f"{key} after ({after.width}px), same spot", fill='black', font=F)
    sheet.paste(a, (10, 50)); sheet.paste(b, (S + 20, 50)); sheet.save(path, quality=90)

def process(plan_path, src, out):
    plan = json.load(open(plan_path)); os.makedirs(out, exist_ok=True); pairs = []
    for it in plan['images']:
        act = it['action']; f = find(src, it['key'])
        if act == 'cut' or not f: continue
        print('start', it['key'], act, flush=True); t = time.time(); im = load(f)
        if it.get('crop'): im = im.crop(tuple(it['crop']))  # a square crop, or one product cut from a group photo, in source pixels, before any upscale
        res = im; edge = None
        for step in act.split('+'):
            pre = res
            if step == 'studio': res = studio(res)
            elif step == 'studio_brand': res = studio(res, (243, 235, 219), (218, 201, 173), it.get("lit", False), it.get("keep_white", False))  # Aviorio cream backdrop, warmed slightly on Aahil's ask (Nov 30)
            elif step == 'cream': res = cream(res)  # white or grey background to cream, photo kept
            elif step == 'cream_flat': res = cream(res, False)  # a pure line drawing, recoloured as a whole
            elif step == 'cream_chart': res = cream(res, 'chart')  # a size chart with a real product photo: the product's own white stays white
            elif step == 'cream_wall': res = cream_wall(res)  # tinted plain wall (beige, tan) that cream() leaves patchy: all but the product to cream, brightness kept (Aahil, Dec 14)
            elif step == 'cream_white': res = cream(res, 'white')  # a white product on white: every object protected, only edge-joined background recoloured
            elif step == 'dehalo': res = dehalo(res)  # after cream: removes a white rim the mask kept (Aahil, Dec 13)
            elif step == 'cream_flood': res = cream_flood(res, it.get('flood_tol', 6))  # white product in a size chart on white: edge-joined background only, no mask (Aahil, Dec 12). Raise flood_tol (25 to 35) when a white or light grey halo is left round the product
            elif step == 'cream_mirror':  # a symmetric product with one side washed out: needs "product_box" in source pixels
                k = res.size[0] / im.size[0]; res = cream_mirror(res, [round(v * k) for v in it['product_box']])
            elif step in ('upscale', 'sharpen'): res = upscale(res)
            elif step == 'detext': res = detext(res, it.get('text_boxes'), it.get('clear_boxes'))
            elif step != 'keep': raise SystemExit(f"Unknown action '{step}' for {it['key']}")
            if step.startswith('cream') and step != 'cream_flat':
                run, box = guessed_edge(pre, res)
                if edge is None or run > edge[0]: edge = (run, box, pre, res)
        role = '-'.join(str(it.get('role', 'image')).lower().split())
        name = f"{it['position']:02d}-{role}-{it['key']}.jpg"
        res.save(os.path.join(out, name), quality=92); it['output'] = name
        pairs.append((it['position'], im, res, f"{it['position']}. {it['role']}: {act}")); print(name, act, res.size, round(time.time() - t, 1), 's', flush=True)
        if edge and edge[0] > 0.05:  # the outline was guessed where the photo shows no edge: write a before|after zoom to check
            it['edge_check'] = f"look: {edge[0]:.0%} of the short side has no edge in the photo"
            x, y, w, h = edge[1]; c = max(w, h) + 80; cx, cy = x + w // 2, y + h // 2
            bx = (max(0, cx - c // 2), max(0, cy - c // 2), min(res.size[0], cx + c // 2), min(res.size[1], cy + c // 2))
            z = Image.new('RGB', (1220, 600), 'white'); z.paste(edge[2].crop(bx).resize((600, 600)), (0, 0)); z.paste(edge[3].crop(bx).resize((600, 600)), (620, 0))
            z.save(os.path.join(out, f"edge-{it['position']:02d}-{it['key']}.jpg"), quality=90); print('EDGE CHECK', it['key'], edge[0], flush=True)
        if 'upscale' in act or 'sharpen' in act: zoom(im, res, os.path.join(out, f"zoom-{it['position']:02d}-{it['key']}.jpg"), it['key'])
    json.dump(plan, open(os.path.join(out, 'plan_result.json'), 'w'), indent=1)
    R = 420; F = font(22); pairs.sort(key=lambda p: p[0]); pairs = [p[1:] for p in pairs]
    sheet = Image.new('RGB', (2 * R + 40, len(pairs) * (R + 40)), 'white'); d = ImageDraw.Draw(sheet)
    for i, (a, b, lab) in enumerate(pairs):
        y = i * (R + 40); d.text((10, y + 6), lab, fill='black', font=F)
        for k, im in enumerate((a, b)):
            im = im.copy(); im.thumbnail((R, R)); sheet.paste(im, (10 + k * (R + 20), y + 36))
    sheet.save(os.path.join(out, 'preview.jpg'), quality=85)
    review_grid(plan, src, out)

def review_grid(plan, src, out):
    # numbered grid of EVERY photo in store order, with the skill's call under each, so Aahil sees
    # them all and can answer in one line, e.g. "cut 2, keep 5" (Aahil, Nov 30: show me all the images)
    whole = {it['url'] for it in plan['images'] if not it.get('crop')}
    items = [it for it in plan['images'] if not (it.get('crop') and it['url'] in whole)]  # skip only cut-outs of a photo already in the grid; square crops stay
    if not items: return
    T, cols = 380, 4; F = font(30); f2 = font(20)
    rows = (len(items) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * (T + 16) + 16, rows * (T + 90) + 16), (242, 236, 226)); d = ImageDraw.Draw(sheet)
    for n, it in enumerate(items):
        p = glob.glob(os.path.join(src, it['key'] + '.*'))
        if not p: continue
        im = Image.open(p[0]).convert('RGB'); im.thumbnail((T, T))
        x = 16 + (n % cols) * (T + 16); y = 16 + (n // cols) * (T + 90)
        sheet.paste(im, (x + (T - im.width) // 2, y + (T - im.height) // 2))
        act = it.get('action', 'keep'); role = str(it.get('role', ''))
        call = it.get('call') or (('cut ' + str(it.get('why', role))) if act == 'cut' else ('keep ' + role + (' sharpen' if 'upscale' in act else '')))
        col = (40, 120, 60) if call.startswith('keep') else (200, 30, 30) if call.startswith('cut') else (180, 120, 0)
        d.text((x, y + T + 6), str(n + 1), fill=(66, 45, 35), font=F)
        d.text((x + 50, y + T + 12), call[:34], fill=col, font=f2)
        it['review_no'] = n + 1
    sheet.save(os.path.join(out, 'review_grid.jpg'), quality=85)
    json.dump(plan, open(os.path.join(out, 'plan_result.json'), 'w'), indent=1)

def grid(plan_path, src, out):
    """Only the review grid, no processing: fast way to show Aahil every photo with its call."""
    os.makedirs(out, exist_ok=True); review_grid(json.load(open(plan_path)), src, out)

def fetch(plan_path, src):
    os.makedirs(src, exist_ok=True)
    for it in json.load(open(plan_path))['images']:
        ext = '.png' if '.png' in it['url'].split('?')[0].lower() else '.jpg'
        req = urllib.request.Request(it['url'], headers={'User-Agent': 'Mozilla/5.0'})
        open(os.path.join(src, it['key'] + ext), 'wb').write(urllib.request.urlopen(req, timeout=60).read()); print('fetched', it['key'], flush=True)

if __name__ == '__main__':
    cmd = sys.argv[1]
    {'audit': lambda: audit(sys.argv[2], sys.argv[3]), 'process': lambda: process(*sys.argv[2:5]),
     'fetch': lambda: fetch(sys.argv[2], sys.argv[3]), 'grid': lambda: grid(*sys.argv[2:5])}[cmd]()
