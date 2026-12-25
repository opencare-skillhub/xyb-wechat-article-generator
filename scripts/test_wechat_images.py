"""离线回归，所有微信写操作均用替身。"""
import io
import json
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
PUSH = runpy.run_path(str(ROOT / 'scripts/push-draft.py'))
WX = 'https://mmbiz.qpic.cn/img/0?from=appmsg&wx_fmt=png'


class ImageTests(unittest.TestCase):
    def test_upload(self):
        upload = Mock(return_value={'url': WX})
        src = 'https://example.org/logo.png?x=mmbiz.qpic.cn'
        body = f"""<a href="{src}">链接</a><img src='{src}'><IMG data-src="{src}" src="placeholder">"""
        with patch.dict(PUSH['rehost'].__globals__, upload=upload), patch(
                'urllib.request.urlopen', return_value=io.BytesIO(b'fake')):
            result = PUSH['rehost']('test', body, '.')
            self.assertEqual(upload.call_count, 1)
            self.assertEqual(upload.call_args.args[1], 'media/uploadimg')
            self.assertEqual(result.count(WX), 2)
            self.assertIn(f'href="{src}"', result)
            self.assertEqual(PUSH['rehost']('test', result, '.'), result)
            self.assertEqual(upload.call_count, 1)

    def test_reject(self):
        for body in ['', '<img src="x">', '<img src="https://mmbiz.qpic.cn.invalid/x">',
                     f'<img src="{WX}" data-src="bad">', '<img>']:
            with self.subTest(body=body), self.assertRaises(SystemExit):
                PUSH['verify_images'](body, 1)

    def test_push(self):
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / 'x.html'
            f.write_text('<img src="logo.png">')
            logo = Path(folder) / 'logo.png'
            logo.write_bytes(b'test')
            def api(url, data):
                if '/draft/add?' in url:
                    self.assertIn(WX, json.loads(data)['articles'][0]['content'])
                    return {'media_id': 'test'}
                self.assertIn('/draft/get?', url)
                return {'news_item': [{'title': 'test', 'content': f'<img data-src="{WX}">'}]}
            with patch.dict(PUSH['main'].__globals__, token=lambda _: 'test', call=api,
                            upload=Mock(side_effect=[{'url': WX}, {'media_id': 'cover'}])), patch.object(
                    sys, 'argv', ['script', 'push', str(f), '--title', 'test', '--cover', str(logo)]):
                PUSH['main']()

    def test_logo_and_cover(self):
        verify = runpy.run_path(str(ROOT / 'scripts/verify-article.py'))
        layout = runpy.run_path(str(ROOT / 'scripts/verify-layout.py'))
        wx_logo = 'https://mmbiz.qpic.cn' + verify['XYB_LOGO'] + '/0?from=appmsg'
        tag = f'<img alt="小胰宝" referrerpolicy="no-referrer" src="{wx_logo}">'
        check = verify['check_images']
        self.assertFalse(check(tag, False, True))
        self.assertTrue(check(tag, True, True))
        for url in ('assets/icons/xyb.png', 'https://picgo-1302991947.cos.ap-guangzhou.myqcloud.com/images/xyb.png'):
            self.assertFalse(check(tag.replace(wx_logo, url), False, False))
            self.assertTrue(check(tag.replace(wx_logo, url), False, True))
        for f in (ROOT / 'assets/template11_xxb').glob('小馨*.html'):
            body = PUSH['slim'](f.read_text())
            self.assertFalse(check(body, True, True))
            self.assertTrue(check(body, False, True))
            self.assertTrue(check(re.sub('<img[^>]+>', '', body, count=1), True, True))
            self.assertTrue(check(re.sub('<img[^>]+>', tag, body, count=1), True, True))
            paras = layout['paras'](body)
            i, styles = layout['cover_index'](body, paras)
            self.assertIn('天数' if '每日' in f.name else '文章主标题', paras[i]['inner'])
            self.assertEqual(sum(sum(layout['shorthand'](style, 'padding')[1::2])
                                 for style in styles), 84)

    def test_templates(self):
        templates = list((ROOT / 'assets/template11_xxb').glob('小馨*.html'))
        self.assertEqual(len(templates), 2)
        with tempfile.TemporaryDirectory() as folder:
            f = Path(folder) / 'sample.html'
            for template in templates:
                self.assertEqual(template.read_bytes(), (ROOT / 'examples' / template.name).read_bytes())
                body = PUSH['slim'](template.read_text())
                clean = re.sub('【[^】]+】', '示例', body).replace('href="#"', 'href="https://example.org/"').replace('... 更多往期 ...', '往期')
                clean = PUSH['rehost'](None, clean, '.')
                for content, expected in [(body, 1), (clean, 0), (clean.replace('关于小馨宝', ''), 1),
                                          (clean.replace('no-referrer', 'unsafe-url'), 1)]:
                    f.write_text(content)
                    r = subprocess.run([sys.executable, str(ROOT / 'scripts/verify-article.py'), '--wechat', str(f)],
                                       capture_output=True, text=True, timeout=10)
                    self.assertEqual(r.returncode, expected, r.stdout + r.stderr)


if __name__ == '__main__':
    unittest.main()
