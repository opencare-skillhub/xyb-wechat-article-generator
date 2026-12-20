#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公众号配图尺寸加工（macOS sips，零依赖）。2026-12-18 Muse。

agent 生成的原图 -> 发布规格：
  body  正文图：宽 1080，JPEG，自动压到 <1MB（微信 uploadimg 上限）
  cover 封面：中心裁 2.35:1 -> 900x383（注意：分享时微信裁中心 1:1，
        生成原图时主体和标题区必须放在画面中央，边缘只放背景）
  square 1:1 图：中心裁方图 -> 1080x1080（分享卡/贴图/小绿书）

用法:
  prepare-images.py body 原图.png [输出.jpg]
  prepare-images.py cover 原图.png [输出.jpg]
  prepare-images.py square 原图.png [输出.jpg]
  prepare-images.py all 原图.png 输出前缀    # 一次出 cover+square
"""
import os, subprocess, sys

def sips(*a): subprocess.run(['sips'] + list(a), check=True, capture_output=True)
def dims(f):
    o = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', f],
                       capture_output=True, text=True).stdout
    v = [int(x.split(':')[1]) for x in o.splitlines() if 'pixel' in x]
    return v[0], v[1]

def crop_ratio(src, dst, ratio, out_w, out_h):
    w, h = dims(src)
    if w / h > ratio: cw, ch = int(h * ratio), h
    else: cw, ch = w, int(w / ratio)
    sips('-c', str(ch), str(cw), src, '--out', dst)
    sips('-z', str(out_h), str(out_w), dst)
    sips('-s', 'format', 'jpeg', '-s', 'formatOptions', '88', dst, '--out', dst)
    return dst

def body(src, dst):
    w, h = dims(src)
    if w > 1080: sips('--resampleWidth', '1080', src, '--out', dst)
    else: sips('-s', 'format', 'jpeg', src, '--out', dst)
    for q in (88, 80, 70, 60):
        sips('-s', 'format', 'jpeg', '-s', 'formatOptions', str(q), dst, '--out', dst)
        if os.path.getsize(dst) < 1000 * 1000: break
    return dst

if __name__ == '__main__':
    mode, src = sys.argv[1], os.path.expanduser(sys.argv[2])
    if mode == 'all':
        pre = sys.argv[3]
        outs = [crop_ratio(src, pre + '-cover.jpg', 900/383, 900, 383),
                crop_ratio(src, pre + '-square.jpg', 1, 1080, 1080)]
    elif mode == 'cover':
        outs = [crop_ratio(src, sys.argv[3] if len(sys.argv) > 3 else 'cover.jpg', 900/383, 900, 383)]
    elif mode == 'square':
        outs = [crop_ratio(src, sys.argv[3] if len(sys.argv) > 3 else 'square.jpg', 1, 1080, 1080)]
    else:
        outs = [body(src, sys.argv[3] if len(sys.argv) > 3 else os.path.splitext(src)[0] + '-wx.jpg')]
    for o in outs: print(o, dims(o), '%dKB' % (os.path.getsize(o) // 1024))
