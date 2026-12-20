#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把生成好的公众号 inline HTML 推进微信草稿箱（官方 API，纯标准库）。

2026-12-18 由 Muse 从 wechat-tech-article 技能移植，适配本技能的 HTML 成品：
- 外链图（Unsplash/COS 等）自动下载 -> media/uploadimg 换微信图床（不换会被微信过滤）；mmbiz 图保留
- 安全瘦身：去注释/box-sizing/标签间空白；正文仍 >=20000 字符则明确拒绝并报数
  （微信 draft/add 上限 2 万字符；长文要么拆篇，要么走后台手动粘贴，编辑器上限更高）
- 封面必填（永久素材）；只到草稿箱，没有发表/群发/删草稿命令，发表由人后台点

凭据：~/mp-<账号>-wechat.env，两行 AppID= / APP_secret=（本人填，不经聊天）
用法：
  push-draft.py check [--account xiaoyibao]
  push-draft.py push 文章.html --title "标题(<=32字)" --cover 封面.jpg [--author 小胰宝] [--digest 摘要] [--account xiaoyibao]
"""
import json, os, re, sys, tempfile, time, urllib.request, uuid

API = 'https://api.weixin.qq.com/cgi-bin'
HERE = os.path.dirname(os.path.abspath(__file__))

def cfg(account):
    f = os.path.expanduser('~/mp-%s-wechat.env' % account)
    if not os.path.exists(f):
        sys.exit('缺凭据文件 %s（两行 AppID= / APP_secret=）' % f)
    c = {}
    for line in open(f, encoding='utf-8'):
        if '=' in line:
            k, v = line.split('=', 1); c[k.strip().lower()] = v.strip().strip('"').strip("'")
    return c.get('appid'), c.get('app_secret') or c.get('appsecret') or c.get('secret')

def call(url, data=None, ctype='application/json; charset=utf-8'):
    req = urllib.request.Request(url, data=data, headers={'Content-Type': ctype} if data else {})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))

def token(account):
    appid, secret = cfg(account)
    cache = os.path.join(tempfile.gettempdir(), '.wx-token-%s.json' % account)
    if os.path.exists(cache):
        d = json.load(open(cache))
        if d.get('exp', 0) > time.time() + 300:
            return d['token']
    for _ in range(6):  # 出口 IP 池轮换时等轮到已加白的
        r = call(API + '/stable_token', json.dumps(
            {'grant_type': 'client_credential', 'appid': appid, 'secret': secret,
             'force_refresh': False}).encode())
        if r.get('errcode') != 40164:
            break
        time.sleep(2)
    if 'access_token' not in r:
        sys.exit('拿 token 失败: errcode=%s %s\n40164=把 errmsg 里的 IP 加进公众号后台 设置与开发→基本配置→IP白名单'
                 % (r.get('errcode'), r.get('errmsg')))
    json.dump({'token': r['access_token'], 'exp': time.time() + r.get('expires_in', 7200)}, open(cache, 'w'))
    os.chmod(cache, 0o600)
    return r['access_token']

def upload(tok, endpoint, path):
    b = uuid.uuid4().hex; name = os.path.basename(path)
    ext = name.rsplit('.', 1)[-1].lower() if '.' in name else 'jpg'
    mime = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png', 'gif': 'image/gif'}.get(ext, 'image/jpeg')
    data = ('--%s\r\nContent-Disposition: form-data; name="media"; filename="%s"\r\nContent-Type: %s\r\n\r\n'
            % (b, name, mime)).encode() + open(path, 'rb').read() + ('\r\n--%s--\r\n' % b).encode()
    return call('%s/%s?access_token=%s%s' % (API, endpoint, tok, '&type=image' if 'material' in endpoint else ''),
                data, 'multipart/form-data; boundary=%s' % b)

def slim(s):
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = s.replace('box-sizing: border-box;', '').replace('box-sizing:border-box;', '')
    s = re.sub(r'>\s+<', '><', s)
    return s.strip()

def rehost(tok, body, base):
    for src in sorted(set(re.findall(r'<img[^>]+src="([^"]+)"', body))):
        if 'mmbiz.qpic.cn' in src or 'mmbiz.qlogo.cn' in src:
            continue
        if src.startswith('http'):
            ext = '.png' if '.png' in src else '.jpg'
            pth = os.path.join(tempfile.gettempdir(), 'wximg-%s%s' % (uuid.uuid4().hex[:8], ext))
            req = urllib.request.Request(src, headers={'User-Agent': 'Mozilla/5.0'})
            try:
                open(pth, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
            except Exception as e:
                sys.exit('外链图下载失败 %s: %s（查代理/换图后重试）' % (src[:80], e))
        else:
            pth = src if os.path.isabs(src) else os.path.join(base, src)
            if not os.path.exists(pth):
                sys.exit('本地图不存在: %s' % pth)
        r = upload(tok, 'media/uploadimg', pth)
        if 'url' not in r:
            sys.exit('图上传微信图床失败 %s: %s' % (src[:80], r))
        body = body.replace(src, r['url'])
        print('图已换微信图床: %s' % src[:70])
    return body

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    args = sys.argv[2:]
    opt, pos, i = {}, [], 0
    while i < len(args):
        if args[i].startswith('--'):
            opt[args[i][2:]] = args[i + 1]; i += 2
        else:
            pos.append(args[i]); i += 1
    account = opt.get('account', 'xiaoyibao')
    tok = token(account)
    if cmd == 'check':
        print('账号 %s 凭据与 IP 白名单 OK' % account); return
    if cmd != 'push' or not pos:
        sys.exit(__doc__)
    f = pos[0]
    title = opt.get('title') or sys.exit('缺 --title')
    if len(title) > 32:
        sys.exit('标题 %d 字，微信上限 32 字' % len(title))
    body = slim(open(f, encoding='utf-8').read())
    body = rehost(tok, body, os.path.dirname(os.path.abspath(f)))
    if len(body) >= 20000:
        sys.exit('正文瘦身后仍 %d 字符，超微信草稿 2 万上限。拆篇，或走后台手动粘贴（编辑器上限更高）。' % len(body))
    cover = opt.get('cover') or sys.exit('缺 --cover，图文草稿封面必填')
    r = upload(tok, 'material/add_material', os.path.expanduser(cover))
    if 'media_id' not in r:
        sys.exit('封面上传失败: %s' % r)
    art = {'article_type': 'news', 'title': title, 'author': opt.get('author', '')[:16],
           'digest': opt.get('digest', '')[:128], 'content': body,
           'thumb_media_id': r['media_id'], 'need_open_comment': 1, 'only_fans_can_comment': 0}
    r = call(API + '/draft/add?access_token=' + tok,
             json.dumps({'articles': [art]}, ensure_ascii=False).encode('utf-8'))
    if 'media_id' not in r:
        sys.exit('draft/add 失败: %s' % r)
    mid = r['media_id']
    back = call(API + '/draft/get?access_token=' + tok, json.dumps({'media_id': mid}).encode())
    got = (back.get('news_item') or [{}])[0]
    print('草稿已进草稿箱 media_id=%s\n回读标题: %s  正文字符: %d\n%s\n后台 mp.weixin.qq.com → 草稿箱，发表由人点。'
          % (mid, got.get('title'), len(got.get('content', '')),
             '回读一致' if got.get('title') == title else '警告: 回读标题不一致'))

if __name__ == '__main__':
    main()
