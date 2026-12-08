import zipfile,re,sys,os,html
src,out,mdir,pref=sys.argv[1:5]
z=zipfile.ZipFile(src)
x=z.read('word/document.xml').decode('utf8')
rels={}
for rel in re.findall(r'<Relationship [^>]*>',z.read('word/_rels/document.xml.rels').decode()):
    i=re.search(r'Id="([^"]+)"',rel); t=re.search(r'Target="([^"]+)"',rel)
    if i and t: rels[i.group(1)]=t.group(1)
x=re.sub(r'<mc:Fallback>.*?</mc:Fallback>','',x,flags=re.S)
x=re.sub(r'<w:del\b.*?</w:del>','',x,flags=re.S)
def dr(m):
    seg=m.group(0); res=''
    for tb in re.findall(r'<w:txbxContent>(.*?)</w:txbxContent>',seg,re.S):
        tx=' / '.join(filter(None,(para(p).strip() for p in re.findall(r'<w:p\b[^>]*>.*?</w:p>',tb,re.S))))
        if tx: res+=f'<w:r><w:t>[[BOX:{html.escape(tx,quote=False)}]]</w:t></w:r>'
    for rid in re.findall(r'(?:a:blip r:embed|v:imagedata r:id)="([^"]+)"',seg):
        t=rels.get(rid,'')
        if 'media/' in t:
            name=pref+'-'+os.path.basename(t); os.makedirs(mdir,exist_ok=True)
            open(os.path.join(mdir,name),'wb').write(z.read('word/'+t.split('word/')[-1])); res+=f'<w:r><w:t>[[IMG:{name}]]</w:t></w:r>'
    return res
def para(p):
    p=re.sub(r'<w:drawing>.*?</w:drawing>|<w:pict>.*?</w:pict>|<w:object\b.*?</w:object>',dr,p,flags=re.S)
    o=[]
    for r in re.finditer(r'<w:r\b[^>]*>(.*?)</w:r>',p,re.S):
        body=r.group(1)
        pr=re.search(r'<w:rPr>(.*?)</w:rPr>',body,re.S); pr=pr.group(1) if pr else ''
        t=''
        for m in re.finditer(r'<w:t(?:\s[^>]*)?>([^<]*)</w:t>|<w:tab/>|<w:br/>|<w:sym [^>]*/>',body):
            g=m.group(0)
            if g=='<w:tab/>': t+='\t'
            elif g=='<w:br/>': t+='\n'
            elif g.startswith('<w:sym'): t+=' '
            else: t+=html.unescape(m.group(1))
        if not t: continue
        h=re.search(r'<w:highlight[^>]*>',pr); hl=bool(h and 'w:val="none"' not in h.group(0))
        if not hl and re.search(r'<w:shd [^>]*w:fill="(?!auto|FFFFFF|ffffff)[0-9A-Fa-f]{6}"',pr): hl=True
        c=re.search(r'<w:color w:val="([0-9A-Fa-f]{6})"',pr)
        if not hl and c:
            R,G,B=int(c.group(1)[:2],16),int(c.group(1)[2:4],16),int(c.group(1)[4:],16)
            if R>=0xB0 and G<0x70 and B<0x70: hl=True
        u=re.search(r'<w:u [^>]*>',pr); ul=bool(u and 'w:val="none"' not in u.group(0))
        if '[[' in t: o.append(t); continue
        bd=bool(re.search(r'<w:b/>|<w:b w:val="(?:1|true)"/>',pr))
        if ul and t.strip(): t='<u>'+t+'</u>'
        elif bd and re.fullmatch(r'[A-Za-z]{1,4}',t): t='‹'+t+'›'
        if hl and t.strip(): t='⟦'+t+'⟧'
        o.append(t)
    s=''.join(o)
    for _ in range(3): s=re.sub(r'</u>(\s*)<u>',r'\1',s); s=re.sub(r'⟧(\s*)⟦',r'\1',s)
    return s
lines=[]
body=x[x.find('<w:body>'):]
for blk in re.finditer(r'<w:tbl>.*?</w:tbl>|<w:p\b[^>]*>.*?</w:p>',body,re.S):
    b=blk.group(0)
    if b.startswith('<w:tbl>'):
        for row in re.findall(r'<w:tr\b.*?</w:tr>',b,re.S):
            cells=[]
            for c in re.findall(r'<w:tc>.*?</w:tc>',row,re.S):
                cells.append('\n'.join(filter(None,(para(p).strip() for p in re.findall(r'<w:p\b[^>]*>.*?</w:p>',c,re.S)))))
            lines.append(' || '.join(cells))
    else: lines.append(para(b))
open(out,'w').write('\n'.join(lines))
