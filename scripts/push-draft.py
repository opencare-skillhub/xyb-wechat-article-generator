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
  push-draft.py images 文章.html --output 归档.html [--account xiaoyibao]
  push-draft.py check [--account xiaoyibao]
  push-draft.py push 文章.html --title "标题(<=32字)" --cover 封面.jpg [--author 小胰宝] [--digest 摘要] [--account xiaoyibao]
"""
import argparse, html, urllib.parse
from html.parser import HTMLParser
from pathlib import Path
import json, os, re, sys, tempfile, time, urllib.request, uuid

API = 'https://api.weixin.qq.com/cgi-bin'
HERE = os.path.dirname(os.path.abspath(__file__))

def cfg(account):
    f = os.path.expanduser('~/mp-%s-wechat.env' % account)
    if not os.path.exists(f):
        sys.exit('缺凭据文件 %s（两行 AppID= / APP_secret=）' % f)
    c = {}
    for line in Path(f).read_text(encoding='utf-8').splitlines():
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
        d = json.loads(Path(cache).read_text())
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
    with tempfile.NamedTemporaryFile(mode='w', dir=tempfile.gettempdir(), delete=False) as tmp:
        json.dump({'token': r['access_token'], 'exp': time.time() + r.get('expires_in', 7200)}, tmp)
    os.replace(tmp.name, cache)
    return r['access_token']

def upload(tok, endpoint, path):
    b = uuid.uuid4().hex; name = os.path.basename(path)
    ext = name.rsplit('.', 1)[-1].lower() if '.' in name else 'jpg'
    mime = {'jpg': 'image/jpeg', 'jpeg': 'image/jpeg', 'png': 'image/png', 'gif': 'image/gif'}.get(ext, 'image/jpeg')
    data = ('--%s\r\nContent-Disposition: form-data; name="media"; filename="%s"\r\nContent-Type: %s\r\n\r\n'
            % (b, name, mime)).encode() + Path(path).read_bytes() + ('\r\n--%s--\r\n' % b).encode()
    return call('%s/%s?access_token=%s%s' % (API, endpoint, tok, '&type=image' if 'material' in endpoint else ''),
                data, 'multipart/form-data; boundary=%s' % b)

def slim(s):
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    s = s.replace('box-sizing: border-box;', '').replace('box-sizing:border-box;', '')
    s = re.sub(r'>\s+<', '><', s)
    return s.strip()

IMG = re.compile(r"""<img\b(?:[^>"']|"[^"]*"|'[^']*')*>""", re.I)

def wechat_url(src):
    u = urllib.parse.urlsplit(src)
    return (u.scheme in ('http', 'https') and u.netloc.lower() == 'mmbiz.qpic.cn'
            and len(u.path) > 1 and not re.search(r'\s', src))

class Picture(HTMLParser):
    def handle_starttag(self, tag, attrs):
        self.attrs = dict(attrs)
        self.urls = [v or '' for k, v in attrs if k in ('src', 'data-src')]
        if not self.urls or len(self.attrs) != len(attrs) or 'srcset' in self.attrs:
            sys.exit('图片缺少地址、属性重复或含 srcset，请先规范为单个 src')

def picture(tag):
    parser = Picture()
    parser.feed(tag)
    if not hasattr(parser, 'urls'):
        sys.exit('无法解析图片标签')
    return parser

def pictures(body):
    tags = IMG.findall(body)
    if len(tags) != len(re.findall(r'<img\b', body, re.I)):
        sys.exit('图片标签不完整')
    return [picture(tag) for tag in tags]

def verify_images(body, expected):
    pics = pictures(body)
    if len(pics) != expected:
        sys.exit('图片数量不符，预期 %d，实际 %d' % (expected, len(pics)))
    for i, pic in enumerate(pics, 1):
        if not all(wechat_url(src) for src in pic.urls):
            sys.exit('第 %d 张图片仍有非微信图库地址' % i)
    print('微信图库地址校验通过，共 %d 张' % len(pics))

def rehost(tok, body, base):
    pics = pictures(body)
    cache = {}
    def replace(match):
        pic = picture(match.group())
        attrs = pic.attrs
        src = attrs.get('data-src') or attrs.get('src')
        if not src:
            sys.exit('图片地址为空')
        if src not in cache:
            if wechat_url(src):
                cache[src] = src
            else:
                u = urllib.parse.urlsplit(src)
                if u.scheme in ('http', 'https'):
                    req = urllib.request.Request(src, headers={'User-Agent': 'Mozilla/5.0'})
                    with urllib.request.urlopen(req, timeout=60) as response:
                        data = response.read()
                    ext = '.png' if data.startswith(b'\x89PNG') else '.gif' if data.startswith(b'GIF8') else '.jpg'
                    with tempfile.NamedTemporaryFile(suffix=ext) as tmp:
                        tmp.write(data)
                        tmp.flush()
                        result = upload(tok, 'media/uploadimg', tmp.name)
                else:
                    path = os.path.join(base, src)
                    if u.scheme or u.netloc or not os.path.isfile(path):
                        sys.exit('图片路径不存在或协议不支持')
                    result = upload(tok, 'media/uploadimg', path)
                if not wechat_url(result.get('url') or ''):
                    sys.exit('微信图片上传失败或返回域名异常，errcode=%s' % result.get('errcode'))
                cache[src] = result['url']
        attrs.pop('data-src', None)
        attrs['src'] = cache[src]
        attrs['referrerpolicy'] = 'no-referrer'
        return '<img ' + ' '.join(k if v is None else '%s="%s"' % (k, html.escape(v, quote=True).replace('&amp;', '&') if k == 'src' else html.escape(v, quote=True))
                                  for k, v in attrs.items()) + '>'
    body = IMG.sub(replace, body)
    verify_images(body, len(pics))
    return body

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['check', 'images', 'push'])
    parser.add_argument('article', nargs='?')
    parser.add_argument('--account')
    for option in ('output', 'cover', 'title', 'author', 'digest'):
        parser.add_argument('--' + option, default='')
    opt = vars(parser.parse_args())
    cmd, account, f = opt['command'], opt['account'] or 'xiaoyibao', opt['article']
    if cmd == 'check':
        token(account)
        print('账号 %s 已获取可用期内的 token' % account)
        return
    if not f:
        parser.error('缺文章路径')
    output = opt.get('output')
    if output and os.path.lexists(output):
        sys.exit('输出文件已存在，请另选路径')
    if cmd == 'images' and not output:
        sys.exit('缺 --output 归档.html')
    body = slim(Path(f).read_text(encoding='utf-8'))
    if cmd == 'push' and not os.path.isfile(os.path.expanduser(opt.get('cover', ''))):
        sys.exit('缺少有效封面 --cover')
    if '小馨宝 · ' in body:
        if re.search(r'【[^】]+】|href=["\x27]#["\x27]|更多往期|发布后请将', body):
            sys.exit('小馨宝模板尚有占位符或空链接')
    title = opt['title']
    if cmd == 'push' and not title:
        sys.exit('缺 --title')
    if len(title) > 32:
        sys.exit('标题 %d 字，微信上限 32 字' % len(title))
    sources = [pic.attrs.get('data-src') or pic.attrs.get('src') for pic in pictures(body)]
    if any(not src for src in sources):
        sys.exit('图片地址为空')
    needs_api = cmd == 'push' or any(not wechat_url(src) for src in sources)
    if needs_api and '小馨宝 · ' in body and not opt['account']:
        sys.exit('小馨宝稿件请显式指定 --account，避免误用默认账号')
    tok = token(account) if needs_api else None
    body = rehost(tok, body, os.path.dirname(os.path.abspath(f)))
    if output:
        with open(output, 'x', encoding='utf-8') as archive:
            archive.write(body)
        print('已保存微信图片版 HTML:', output)
    if cmd == 'images':
        return
    if len(body) >= 20000:
        sys.exit('正文瘦身后仍 %d 字符，超微信草稿 2 万上限。拆篇，或走后台手动粘贴（编辑器上限更高）。' % len(body))
    cover = opt['cover']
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
    print('草稿已创建，media_id=%s，回读失败时请勿重复推送' % mid, flush=True)
    back = call(API + '/draft/get?access_token=' + tok, json.dumps({'media_id': mid}).encode())
    got = (back.get('news_item') or [{}])[0]
    if got.get('title') != title or not got.get('content'):
        sys.exit('草稿回读失败、标题不一致或正文为空')
    verify_images(got['content'], len(pictures(body)))
    print('草稿回读标题一致，正文字符 %d' % len(got['content']))

if __name__ == '__main__':
    main()
