import re,sys,json,os,html
QRE=re.compile(r'^\s*(?:Question|Câu|Q)?\s*(\d{1,2})\s*[.:)]\s*(.*)$',re.S)
def clean(s): return s.replace('⟦','').replace('⟧','')
def nob(s): return s.replace('‹','').replace('›','')
def strip_u(s): return re.sub(r'</?u>|[‹›]','',s)
def plain(s): return re.sub(r'\s+',' ',nob(strip_u(clean(s)))).strip()
def lines_of(path):
    out=[]
    for l in open(path).read().split('\n'):
        for c in l.split(' || '):
            for c2 in c.split('\n'):
                for c3 in re.split(r'(?<=\S)[ \t\u2003]+(?=(?:<u>)?(?:Question|Câu)\s*\d{1,2}\s*[.:])',c2): out.append(c3.rstrip())
    # remove duplicated consecutive blocks (textbox + fallback copies)
    res=[]
    for x in out:
        res.append(x)
        for k in range(1,9):
            if len(res)>=2*k and [plain(a) for a in res[-k:]]==[plain(a) for a in res[-2*k:-k]] and any(plain(a) for a in res[-k:]) and len(' '.join(plain(a) for a in res[-k:]))>15:
                del res[-k:]; break
    return res
OPT0=re.compile(r'(?:(?<=^)|(?<=[\s⟦>]))⟦?([A-H])\s*[.)]\s')
class _O:
    def finditer(self,t):
        t2=re.sub(r'\(?A,\s*B,?\s*C,?\s*(?:or|and|hoặc|,)\s*D\)?',lambda m:'#'*len(m.group(0)),t)
        t2=re.sub(r'\(?A\s*[–-]\s*[D-H]\)?',lambda m:'#'*len(m.group(0)),t2)
        return OPT0.finditer(t2)
    def search(self,t):
        return next(iter(self.finditer(t)),None)
OPT=_O()
def split_opts(text):
    """find A. .. B. .. options in text; returns (stem, [(letter,txt,hl)])"""
    t=text.replace('\t','  ')
    ms=[m for m in OPT.finditer(t)]
    # require sequence A,B,C...
    seq=[];exp='A'
    for m in ms:
        if m.group(1)==exp: seq.append(m); exp=chr(ord(exp)+1)
    if len(seq)<2: return text,[]
    stem=t[:seq[0].start()]
    opts=[]
    for i,m in enumerate(seq):
        end=seq[i+1].start() if i+1<len(seq) else len(t)
        seg=t[m.start():end]
        hl='⟦' in seg or (i>0 and False)
        body=t[m.end():end]
        opts.append((m.group(1),body,hl))
    # a highlight opening before letter (e.g. "⟦C. What⟧")
    return stem,opts
def fmt(s):
    s=re.sub(r'(?<![A-Za-z])‹([A-Z])›(?=[a-z])',r'\1',s)
    s=re.sub(r'‹([A-Za-z]{1,4})›(?=[A-Za-z])|(?<=[A-Za-z])‹([A-Za-z]{1,4})›',lambda m:'\x01'+(m.group(1) or m.group(2))+'\x02',s)
    s=nob(s)
    s=html.escape(clean(s),quote=False).replace('&lt;u&gt;','<u>').replace('&lt;/u&gt;','</u>').replace('\x01','<b>').replace('\x02','</b>')
    s=re.sub(r'\[\[IMG:([^\]]+)\]\]',r'<img src="data/fulltest/img/\1" alt="" style="max-width:100%;max-height:260px;display:block;margin:6px 0">',s)
    s=re.sub(r'\[\[BOX:(.*?)\]\]',r'<div class="box">\1</div>',s)
    s=re.sub(r'[ \t ]{2,}',' ',s)
    return s.strip()

INSTR=re.compile(r'^(?:[IVX]+\.|PART|Part|SECTION|Section|PHẦN|Phần|[A-F]\.\s+[A-Z]{3,}|Mark the|Choose|Read|Write|Rewrite|Complete|Supply|Give|Put|Fill|Order|Rearrange|Arrange|Use|Combine|Find|Look|Match|Decide|Identify|Circle|Select)',re.I)
HDR_END=re.compile(r'Thời gian|Mã đề|ĐỀ CHÍNH THỨC|Môn thi|Môn:|gồm|TIẾNG ANH',re.I)
ESSAY=re.compile(r'\b(?:\d{2,3})\s*[–-]\s*(?:\d{2,3})\s*words|write (?:a|an) (?:paragraph|email|letter|passage)|write about',re.I)
def parse(gv,hs):
    L=lines_of(gv); Hs=lines_of(hs)
    Hset=set(plain(x) for x in Hs if x.strip())
    # header end
    st=0
    for i,l in enumerate(L[:20]):
        if HDR_END.search(l): st=i+1
    L=L[st:]
    n=1; ln=1; i=0; ctx=[]; groups=[]; cur=None
    def flush_q(q):
        nonlocal cur, ctx, ctx_id
        if cur is not None and cur['ctx_id']==q['ctx_id'] and cur['qs'][-1].get('inline') and not q.get('inline'):
            c=cur['ctx']; last=max(k for k,x in enumerate(c) if x is cur['qs'][-1]['src'] or x==cur['qs'][-1]['src'])
            k=next((k for k in range(last+1,len(c)) if INSTR.match(plain(c[k]))),len(c))
            new=c[k:]; del c[k:]; ctx_id+=1; ctx=new; q['ctxl']=new; q['ctx_id']=ctx_id
        if cur is None or cur['ctx_id']!=q['ctx_id']:
            cur={'ctx':q['ctxl'],'ctx_id':q['ctx_id'],'qs':[]}; groups.append(cur)
        cur['qs'].append(q)
    ctx_id=0
    def nextq(l,k):
        m=QRE.match(clean(strip_u(l)).replace(' ',' '))
        return m and int(m.group(1))==k
    while i<len(L):
        l=L[i]
        rs=ln>1 and nextq(l,1) and any(INSTR.match(plain(c)) for c in ctx[-4:]) and not nextq(l,ln)
        if nextq(l,ln) or rs:
            if rs: ln=1
            blk=[l]; j=i+1
            # collect continuation
            while j<len(L):
                x=L[j]
                if nextq(x,ln+1) or (nextq(x,1) and INSTR.match(plain(L[j-1]) or 'zz')): break
                body='\n'.join(blk)
                st_,op=split_opts(clean_marks_keep(body))
                letters=[o[0] for o in op]
                if op and len(op)>=4 and not OPT.search(x.replace('\t','  ')):
                    break
                if op and len(op)>=2 and not OPT.search(x.replace('\t','  ')) and (INSTR.match(plain(x)) or len(plain(x))>150):
                    break
                if not op:
                    px=plain(x)
                    if not x.strip(): 
                        # blank: stop if open question already has an answer
                        if '⟦' in body or any(plain(b) not in Hset for b in blk[1:]): break
                        j+=1; continue
                    if OPT.search(x.replace('\t','  ')) or re.match(r'^\s*[a-e]\s*[.)]',clean(x)) or re.match(r'^\s*(→|=>|->|⇒|➔|➝)',clean(x)) or px not in Hset or '⟦' in x:
                        blk.append(x); j+=1; continue
                    # stem continuation for MC: allow up to 6 lines if options appear later before next q
                    look=L[j:j+16]
                    fo=next((ii for ii,y in enumerate(look) if OPT.search(y.replace('\t','  '))),None)
                    if fo is not None and not any(nextq(y,ln+1) for y in look[:fo]) and not INSTR.match(clean(x).strip()):
                        blk.append(x); j+=1; continue
                    break
                else:
                    blk.append(x); j+=1
            q={'n':n,'lines':blk,'ctxl':ctx,'ctx_id':ctx_id}
            flush_q(q); n+=1; ln+=1; i=j; 
            continue
        # inline gap "(n)" in context line
        found=False
        while True:
            m=re.search(r'(?:\(\s*%d\s*\)|\b%d\s*[.:]\s)\s*[_.…\s]*⟦([^⟧]+)⟧'%(ln,ln),l)
            if not m: break
            if not ctx or (groups and groups[-1]['ctx_id']==ctx_id and not found):
                if not (groups and groups[-1]['qs'] and groups[-1]['qs'][-1].get('inline') and groups[-1]['ctx_id']==ctx_id):
                    ctx=[]; ctx_id+=1
            q={'n':n,'lines':[l],'ctxl':ctx,'ctx_id':ctx_id,'inline':m.group(1).strip(),'src':l}
            flush_q(q); n+=1; ln+=1; found=True
        if found:
            ctx.append(l); i+=1; continue
        if cur is not None and ctx and ctx_id==cur['ctx_id']: pass
        if not ctx or (groups and groups[-1]['ctx_id']==ctx_id and not groups[-1]['qs'][-1].get('inline')):
            ctx=[]; ctx_id+=1
        ctx.append(l); i+=1
    return groups,n-1,L
def clean_marks_keep(s): return s
