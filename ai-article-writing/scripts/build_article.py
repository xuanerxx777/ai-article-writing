#!/usr/bin/env python3
"""Build a standalone WeChat-friendly article from a limited Markdown subset."""
import base64, html, re, sys, struct
from pathlib import Path
from urllib.parse import urlsplit

def inline(s):
    s=html.escape(s, quote=True)
    s=re.sub(r'\[([^\]]+)\]\((https?://[^\s)]+)\)',r'<a style="color:#46662b;word-break:break-all;" href="\2">\1</a>',s)
    s=re.sub(r'\*\*(.+?)\*\*',r'<strong style="font-weight:700;">\1</strong>',s)
    return re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)',r'<em>\1</em>',s)

def build(src, dst):
    lines=src.read_text(encoding='utf-8').splitlines(); root=src.parent.resolve(); out=[]; title=''; count=0; para=[]
    pstyle='font-size:16px;line-height:1.9;letter-spacing:0.3px;color:#333333;margin:0 0 17px;overflow-wrap:anywhere;'
    def flush():
        if para: out.append(f'<p style="{pstyle}">'+inline(' '.join(para))+'</p>'); para.clear()
    i=0
    while i<len(lines):
        line=lines[i].strip(); i+=1
        if not line: flush(); continue
        m=re.fullmatch(r'!\[([^\]]*)\]\(([^)]+)\)',line)
        if m:
            flush(); path=(root/m[2]).resolve()
            if not path.is_relative_to(root): raise ValueError('Image outside article directory')
            data=path.read_bytes()
            if data.startswith(b'\x89PNG\r\n\x1a\n') and len(data)>24: mime='png'
            elif data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'): mime='jpeg'
            else: raise ValueError(f'Invalid PNG/JPEG: {path}')
            try:
                from PIL import Image
                with Image.open(path) as im: im.verify()
                with Image.open(path) as im: im.load()
            except ImportError: pass
            out.append(f'<p style="margin:24px 0;text-align:center;"><img alt="{html.escape(m[1],quote=True)}" src="data:image/{mime};base64,{base64.b64encode(data).decode()}" style="display:block;width:100%;max-width:100%;height:auto;margin:0 auto;" /></p>'); count+=1; continue
        if line.startswith('# ' ) and not title: flush(); title=line[2:]; continue
        m=re.match(r'^(#{1,6})\s+(.+)$',line)
        if m:
            flush(); level=2 if len(m[1])<=2 else 3; text=m[2]; text=inline(text)
            out.append(f'<h{level} style="font-size:{23 if level==2 else 18}px;line-height:1.55;color:#242424;margin:34px 0 17px;font-weight:700;">{text}</h{level}>'); continue
        if line=='---': flush(); out.append('<hr style="border:0;border-top:1px solid #ddd;margin:28px 0;"/>'); continue
        if line.startswith('|') and i<len(lines) and re.fullmatch(r'[| :\-]+',lines[i].strip()):
            flush(); rows=[line]; i+=1
            while i<len(lines) and lines[i].strip().startswith('|'): rows.append(lines[i].strip()); i+=1
            out.append('<table style="width:100%;border-collapse:collapse;font-size:14px;line-height:1.6;margin:20px 0;">'+''.join('<tr>'+''.join(f'<{tag} style="border:1px solid #ddd;padding:8px;text-align:left;">{inline(c.strip())}</{tag}>' for c in r.strip('|').split('|'))+'</tr>' for j,r in enumerate(rows) for tag in ['th' if j==0 else 'td'])+'</table>'); continue
        if line.startswith('> '): flush(); out.append(f'<blockquote style="border-left:3px solid #a7c33c;padding:8px 14px;margin:20px 0;{pstyle}">{inline(line[2:])}</blockquote>'); continue
        if re.match(r'^([-*]|\d+\.)\s+',line): flush(); out.append(f'<p style="{pstyle}padding-left:12px;">{inline(line)}</p>'); continue
        if '![' in line or line.startswith('```'): raise ValueError('Use standalone image lines; code blocks require an extended renderer')
        para.append(line)
    flush()
    if not title or not count: raise ValueError('Missing title or actual images')
    body='\n'.join(out)
    if any(x in re.sub(r'<[^>]+>','',body) for x in ('【配图','图片占位','待替换')): raise ValueError('Editorial placeholders remain')
    template='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>__TITLE__</title></head><body style="margin:0;background:#f5f4ef;font-family:system-ui,PingFang SC,Microsoft YaHei,sans-serif;"><main style="max-width:680px;margin:auto;padding:24px 18px;background:#fff;"><aside style="padding:16px 0;border-bottom:1px solid #ddd;margin-bottom:24px;"><button id="copy" style="padding:12px 18px;background:#d8ed47;border:1px solid #333;border-radius:6px;font-size:16px;cursor:pointer;">复制正文（保留格式）</button><p id="status" role="status" style="font-size:13px;color:#555;">复制后粘贴到公众号后台，标题单独填写。若图片被过滤，请手动上传独立图包。</p></aside><h1 style="font-size:26px;line-height:1.5;margin:0 0 28px;">__TITLE__</h1><section id="article" style="font-family:system-ui,PingFang SC,Microsoft YaHei,sans-serif;max-width:100%;">__BODY__</section></main><script>
const article=document.getElementById('article'), statusBox=document.getElementById('status');
function selectBody(){const r=document.createRange();r.selectNodeContents(article);const s=window.getSelection();s.removeAllRanges();s.addRange(r);}
document.getElementById('copy').addEventListener('click',async()=>{try{await navigator.clipboard.write([new ClipboardItem({'text/html':new Blob([article.outerHTML],{type:'text/html'}),'text/plain':new Blob([article.innerText],{type:'text/plain'})})]);statusBox.textContent='已复制正文，请粘贴并预览检查。';}catch(e){selectBody();let ok=false;try{ok=document.execCommand('copy')}catch(e){}if(ok){window.getSelection().removeAllRanges();statusBox.textContent='已复制，请粘贴并检查。';}else{statusBox.textContent='正文已选中，请按 Command+C 或 Ctrl+C 手动复制。';}}});
</script></body></html>'''
    dst.write_text(template.replace('__TITLE__',html.escape(title)).replace('__BODY__',body),encoding='utf-8'); print(f'{dst}: {count} embedded images')
if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('Usage: build_article.py article.md article.html')
    build(Path(sys.argv[1]),Path(sys.argv[2]))
