"""把设计稿 PNG 转成 Android 各密度的启动图标与启动图。

做法：先用线性模型拟合设计稿的斜向渐变背景，再据此算出白色气泡的抗锯齿 alpha，
从而得到透明前景层（自适应图标用），背景层单独用渐变矢量。
运行：E:\\Python\\python.exe scripts/make-icons.py <源图.png>
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RES = os.path.join('android', 'app', 'src', 'main', 'res')
PREVIEW_DIR = os.path.join(os.environ.get('TEMP', '.'), 'rpbar-icon-preview')

# 前景内容占自适应图标画布的比例（安全区是直径 66/108 的圆，需留出对角线余量）
FOREGROUND_RATIO = 0.46
LEGACY_RATIO = 0.66
CORNER_RATIO = 0.225

DENSITIES = {'mdpi': 1.0, 'hdpi': 1.5, 'xhdpi': 2.0, 'xxhdpi': 3.0, 'xxxhdpi': 4.0}

SPLASHES = {
    'drawable': (480, 320),
    'drawable-port-mdpi': (320, 480),
    'drawable-port-hdpi': (480, 800),
    'drawable-port-xhdpi': (720, 1280),
    'drawable-port-xxhdpi': (960, 1600),
    'drawable-port-xxxhdpi': (1280, 1920),
    'drawable-land-mdpi': (480, 320),
    'drawable-land-hdpi': (800, 480),
    'drawable-land-xhdpi': (1280, 720),
    'drawable-land-xxhdpi': (1600, 960),
    'drawable-land-xxxhdpi': (1920, 1280),
}


def fit_gradient(rgb):
    """用最小二乘拟合 color = a + b*x + c*y，返回系数与预测函数。"""
    h, w, _ = rgb.shape
    ys, xs = np.mgrid[0:h, 0:w]
    flat = rgb.reshape(-1, 3)
    # 排除白色气泡像素，只用背景像素拟合
    keep = flat.min(axis=1) < 250
    x = xs.reshape(-1)[keep].astype(np.float64) / (w - 1)
    y = ys.reshape(-1)[keep].astype(np.float64) / (h - 1)
    design = np.stack([np.ones_like(x), x, y], axis=1)
    coef, *_ = np.linalg.lstsq(design, flat[keep].astype(np.float64), rcond=None)

    def predict(height, width):
        py, px = np.mgrid[0:height, 0:width]
        px = px.astype(np.float64) / (width - 1)
        py = py.astype(np.float64) / (height - 1)
        out = coef[0] + coef[1] * px[..., None] + coef[2] * py[..., None]
        return np.clip(out, 0, 255)

    return predict, coef


def extract_bubble(rgb, predict):
    """白色气泡的 RGBA 图层（含抗锯齿边缘）与包围盒。"""
    h, w, _ = rgb.shape
    bg = predict(h, w)
    denom = np.maximum(255.0 - bg, 1.0)
    alpha = ((rgb.astype(np.float64) - bg) / denom).mean(axis=2)
    alpha = np.clip(alpha, 0.0, 1.0)

    # 中值滤波找出真实主体范围，再向外膨胀几像素，用于剔除渐变拟合残留的细小杂纹
    raw = Image.fromarray((alpha * 255).round().astype(np.uint8), 'L')
    core = raw.filter(ImageFilter.MedianFilter(5)).point(lambda v: 255 if v >= 128 else 0)
    core = core.filter(ImageFilter.MaxFilter(7))
    keep = np.asarray(core) > 0
    alpha[~keep] = 0.0

    layer = np.zeros((h, w, 4), np.uint8)
    layer[..., :3] = 255
    layer[..., 3] = (alpha * 255).round().astype(np.uint8)
    image = Image.fromarray(layer, 'RGBA')

    bbox = image.split()[3].getbbox()
    return image.crop(bbox)


def gradient_image(size, predict):
    arr = predict(size, size).round().astype(np.uint8)
    return Image.fromarray(arr, 'RGB').convert('RGBA')


def place(art, canvas, ratio, background):
    """把前景图形等比缩放到画布的 ratio 范围内并居中。"""
    box = int(canvas * ratio)
    scale = min(box / art.width, box / art.height)
    size = (max(1, round(art.width * scale)), max(1, round(art.height * scale)))
    scaled = art.resize(size, Image.LANCZOS)
    out = background.copy()
    out.alpha_composite(scaled, ((canvas - size[0]) // 2, (canvas - size[1]) // 2))
    return out


def rounded_mask(size, radius_ratio):
    mask = Image.new('L', (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1),
                                           radius=size * radius_ratio, fill=255)
    return mask


def circle_mask(size):
    mask = Image.new('L', (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    return mask


def compose_legacy(art, predict, size, round_icon=False):
    ss = 4
    big = size * ss
    canvas = place(art, big, LEGACY_RATIO, gradient_image(big, predict))
    mask = circle_mask(big) if round_icon else rounded_mask(big, CORNER_RATIO)
    out = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    out.paste(canvas, (0, 0), mask)
    return out.resize((size, size), Image.LANCZOS)


def compose_foreground(art, size):
    ss = 4
    big = size * ss
    out = place(art, big, FOREGROUND_RATIO, Image.new('RGBA', (big, big), (0, 0, 0, 0)))
    return out.resize((size, size), Image.LANCZOS)


def compose_splash(art, predict, width, height):
    ss = 2
    big_w, big_h = width * ss, height * ss
    bg = Image.new('RGBA', (big_w, big_h), (255, 255, 255, 255))
    logo_size = int(min(big_w, big_h) * 0.30)
    logo = compose_legacy(art, predict, logo_size)
    bg.alpha_composite(logo, ((big_w - logo_size) // 2, (big_h - logo_size) // 2))
    return bg.convert('RGB').resize((width, height), Image.LANCZOS)


def save(image, folder, name):
    path = os.path.join(RES, folder, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image.save(path, optimize=True)
    return path


def hex_color(rgb):
    return '#%02X%02X%02X' % tuple(int(round(v)) for v in rgb)


def main():
    if len(sys.argv) < 2:
        print('用法: make-icons.py <源图.png>')
        return 1

    source = Image.open(sys.argv[1]).convert('RGB')
    if source.width != source.height:
        side = min(source.size)
        source = source.crop(((source.width - side) // 2, (source.height - side) // 2,
                              (source.width + side) // 2, (source.height + side) // 2))
    rgb = np.asarray(source)

    predict, _ = fit_gradient(rgb)
    art = extract_bubble(rgb, predict)
    corner_tl = predict(rgb.shape[0], rgb.shape[1])[0, 0]
    corner_br = predict(rgb.shape[0], rgb.shape[1])[-1, -1]

    written = []
    for name, scale in DENSITIES.items():
        legacy = int(round(48 * scale))
        written.append(save(compose_legacy(art, predict, legacy), f'mipmap-{name}', 'ic_launcher.png'))
        written.append(save(compose_legacy(art, predict, legacy, round_icon=True),
                            f'mipmap-{name}', 'ic_launcher_round.png'))
        written.append(save(compose_foreground(art, int(round(108 * scale))),
                            f'mipmap-{name}', 'ic_launcher_foreground.png'))

    for folder, (w, h) in SPLASHES.items():
        written.append(save(compose_splash(art, predict, w, h), folder, 'splash.png'))

    # 背景层：渐变矢量，分辨率无关
    bg_xml = f'''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:aapt="http://schemas.android.com/aapt"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path android:pathData="M0,0h108v108h-108z">
        <aapt:attr name="android:fillColor">
            <gradient
                android:type="linear"
                android:startX="0"
                android:startY="0"
                android:endX="108"
                android:endY="108"
                android:startColor="{hex_color(corner_tl)}"
                android:endColor="{hex_color(corner_br)}" />
        </aapt:attr>
    </path>
</vector>
'''
    bg_path = os.path.join(RES, 'drawable', 'ic_launcher_background.xml')
    with open(bg_path, 'w', encoding='utf-8') as fh:
        fh.write(bg_xml)
    written.append(bg_path)

    os.makedirs(PREVIEW_DIR, exist_ok=True)
    compose_legacy(art, predict, 512).save(os.path.join(PREVIEW_DIR, 'icon-512.png'))
    compose_legacy(art, predict, 512, round_icon=True).save(os.path.join(PREVIEW_DIR, 'round-512.png'))
    fg = compose_foreground(art, 432)
    fg_preview = Image.new('RGBA', (432, 432), (40, 48, 120, 255))
    fg_preview.alpha_composite(fg)
    fg_preview.convert('RGB').save(os.path.join(PREVIEW_DIR, 'foreground-432.png'))
    strip = Image.new('RGB', (48 + 72 + 96 + 144 + 192 + 60, 200), (236, 238, 245))
    cursor = 10
    for size in (48, 72, 96, 144, 192):
        icon = compose_legacy(art, predict, size).convert('RGB')
        strip.paste(icon, (cursor, 10))
        cursor += size + 10
    strip.save(os.path.join(PREVIEW_DIR, 'density-strip.png'))

    # 自适应图标在圆形遮罩下的真实观感：只显示中间 72/108 的圆
    adaptive = 432
    visible = int(adaptive * 72 / 108)
    mask = Image.new('L', (adaptive, adaptive), 0)
    ImageDraw.Draw(mask).ellipse(
        ((adaptive - visible) // 2, (adaptive - visible) // 2,
         (adaptive + visible) // 2, (adaptive + visible) // 2), fill=255)
    layered = Image.new('RGBA', (adaptive, adaptive), (0, 0, 0, 0))
    layered.alpha_composite(gradient_image(adaptive, predict))
    layered.alpha_composite(compose_foreground(art, adaptive))
    circle = Image.new('RGBA', (adaptive, adaptive), (0, 0, 0, 0))
    circle.paste(layered, (0, 0), mask)
    preview = Image.new('RGBA', (adaptive, adaptive), (236, 238, 245, 255))
    preview.alpha_composite(circle)
    preview.convert('RGB').save(os.path.join(PREVIEW_DIR, 'adaptive-circle.png'))

    print(f'共写入 {len(written)} 个文件')
    print('前景气泡尺寸:', art.size)
    print('渐变起止:', hex_color(corner_tl), '->', hex_color(corner_br))
    print('预览目录:', PREVIEW_DIR)
    return 0


if __name__ == '__main__':
    sys.exit(main())
