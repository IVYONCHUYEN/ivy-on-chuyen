import sys,os,json,re,html,shutil
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from parse import *
ARROW=re.compile(r'^\s*(→|=>|->|⇒|➔|➝|➜|►)\s*')
def hide(s): return re.sub(r'⟦[^⟧]*⟧','______',s)
OVR={'10':{17:2,32:None},'14':{25:0},'20':{2:1},'24':{10:3},'47':{19:0}}
AFIX={'Land said she':'Lan said she','John asked her she he if/ whether she liked':'John asked her if/whether she liked','is so busy that he can':'is so busy that she can',"'TV series was so":"'The TV series was so",'The guard told to us (that) we would be fined if you littered':'The guard told us (that) we would be fined if we littered','computer programmar':'computer programmer','takes the rest':'takes a rest','make time for his children':'make time for his hobbies'}
def afix(a):
    for k,v in AFIX.items(): a=a.replace(k.lstrip("'"),v.lstrip("'"))
    return re.sub(r'\.\.+$','.',a)
def build(n,src='/tmp/m'):
    g=f'{src}/{n}-GV.txt'; h=f'{src}/{n}-HS.txt'
    if open(g).read().count('⟦')<open(h).read().count('⟦'): g,h=h,g
    groups,cnt,L=parse(g,h)
    Hs=lines_of(h); Hset=set(plain(x) for x in Hs if x.strip())
    Hmap={}
    for x in Hs: Hmap.setdefault(re.sub(r'[^a-z0-9]','',plain(x).lower())[:40],x)
    secs=[]; probs=[]; skipped=[]
    for gi,G in enumerate(groups):
        ctx=[c for c in G['ctx'] if c.strip()]
        intro=[];pas=[]
        for c in ctx:
            if not pas and (INSTR.match(plain(c)) or len(intro)==0 and len(plain(c))<200 and re.search(r'\b(?:choose|mark|read|write|complete|rewrite|supply|give|answer|order|indicate|fill)\b',plain(c),re.I)):
                intro.append(c)
            else: pas.append(c)
        items=[]
        for q in G['qs']:
            num=q['n']
            if q.get('inline') is not None:
                a=q['inline']
                items.append(('gap',[f'({num})',[a] ,''],num)); continue
            text='\n'.join(q['lines'])
            t0=QRE.match(clean(strip_u(q['lines'][0])).replace(' ',' '))
            first=re.sub(r'^\s*(?:⟦)?\s*(?:Question|Câu|Q)?\s*\d{1,2}\s*[.:)]\s*','',q['lines'][0],count=1)
            body='\n'.join([first]+q['lines'][1:])
            stem,opts=split_opts(body)
            if len(opts)>=2:
                hl=[k for k,o in enumerate(opts) if '⟦' in o[1] or '⟧' in o[1] or (k+1<len(opts) and False)]
                # highlight might open right before letter: check raw segment
                if not hl:
                    raw=body.replace('\t','  ')
                    for k,o in enumerate(opts):
                        if re.search(r'⟦\s*%s\s*[.)]'%o[0],raw): hl.append(k)
                hl=sorted(set(hl))
                if len(hl)!=1: probs.append(f'Q{num} mcq highlight={hl} :: {plain(body)[:140]}')
                if num in OVR.get(n,{}):
                    if OVR[n][num] is None: continue
                    hl=[OVR[n][num]]; probs.pop()
                ans=hl[0] if hl else 0
                st=fmt(stem).replace('\n','<br>')
                if not plain(stem): st=''
                ops=[fmt(o[1]).replace('\n',' ').strip().rstrip('.') if False else fmt(o[1]).replace('\n',' ').strip() for o in opts]
                items.append(('mcq',[st,ops,ans,''],num)); continue
            # error identification by underlined parts
            segs=list(re.finditer(r'(⟦\s*)?<u>(.*?)</u>(\s*⟧)?',first))
            if len(segs)>=3 and len(segs)<=5:
                hi=[k for k,m in enumerate(segs) if m.group(1) or m.group(3)]
                if len(hi)==1:
                    st=fmt(re.sub(r'[⟦⟧]','',first))
                    k2=[0]
                    def lab(m):
                        k2[0]+=1; return '<u>'+m.group(1)+'</u><sup>'+'ABCDE'[k2[0]-1]+'</sup>'
                    st=re.sub(r'<u>(.*?)</u>',lab,st)
                    items.append(('mcq',[st,[fmt(m.group(2)) for m in segs],hi[0],''],num)); continue
            # open
            alllines=q['lines']
            ansl=[]; hint=''; stemlines=[first]
            for x in alllines[1:]:
                if '⟦' in x or plain(x) not in Hset:
                    ansl.append(x)
                else: stemlines.append(x)
            if '⟦' in first:
                hs=re.findall(r'⟦([^⟧]*)⟧',first)
                if ARROW.search(clean(first)) or len(' '.join(hs).split())>=4 and not ansl:
                    pass
                if not ansl:
                    ansl=[first]; stemlines=[hide(first)]
            answers=[]
            for x in ansl:
                xs=ARROW.sub('',strip_u(x).strip())
                if '⟦' in xs:
                    pre=plain(xs.split('⟦')[0]); hlt=plain(' '.join(re.findall(r'⟦([^⟧]*)⟧',xs)))
                    if pre and hlt.lower().startswith(pre.lower()[:max(3,len(pre)-2)]):
                        answers.append(hlt.strip('_ ')); continue
                c=plain(xs).strip('_ ')
                if re.fullmatch(r'⟦?.*',x) and '⟦' in x and not ARROW.search(clean(x)) and x is not first:
                    pass
                answers.append(c)
            # if the only answer comes from highlighted bits in stem line, take bits
            if ansl==[first]:
                bits=[plain(b) for b in re.findall(r'⟦([^⟧]*)⟧',first)]
                answers=[' '.join(bits).strip('_ ')]
            # hint: HS version of arrow line
            for x in ansl:
                if ARROW.search(clean(x)):
                    pre=ARROW.sub('',clean(strip_u(x.split('⟦')[0])))
                    hint='→ '+pre.strip()+' …'
                    break
            stemtxt=fmt('\n'.join(stemlines)).replace('\n','<br>')
            if ESSAY.search(plain(text)) or ESSAY.search(' '.join(plain(c) for c in ctx[-3:])):
                skipped.append(num); continue
            if not answers or not any(answers): probs.append(f'Q{num} open no answer :: {plain(text)[:140]}')
            answers=[afix(a) for a in answers]
            answers=[re.sub(r'^(?:=>|→|->)\s*','',re.sub(r'^Hoặc:\s*','',a)).strip() for a in answers if a.strip()]
            mist=re.search(r'mistake|incorrect|error|correct(?:ing)? them',' '.join(plain(c) for c in ctx),re.I)
            if mist and len(answers)==1:
                raw=' '.join(re.findall(r'⟦([^⟧]*)⟧','\n'.join(ansl)))
                pr=re.split(r'\s{2,}|\s*(?:→|->|=>|-)\s*',clean(strip_u(raw)).strip())
                pr=[x for x in pr if x]
                if len(pr)==2:
                    w,c=pr
                    items.append(('gap',[stemtxt+' <br><small>Tìm lỗi sai và viết từ sửa đúng (ví dụ: <i>sai → đúng</i>).</small>',[f'{w} → {c}',c,f'{w} -> {c}',f'{w} - {c}',f'{w} {c}'],''],num)); continue
            if set(a.strip(' .').upper() for a in answers)<= {'T','F','TRUE','FALSE'} and answers:
                a=answers[0].strip(' .').upper()[0]
                items.append(('mcq',[stemtxt.replace(' ___','').rstrip('_ ').rstrip(),['True','False'],0 if a=='T' else 1,''],num)); continue
            long=max([len(a.split()) for a in answers]+[0])
            typ='rewrite' if (long>=4 or hint or '/' in plain(first)) else 'gap'
            if typ=='rewrite': items.append(('rewrite',[stemtxt,hint,answers,''],num))
            else: items.append(('gap',[stemtxt+(' ___' if '___' not in stemtxt else ''),answers,''],num))
        lo=[]
        for c in ctx:
            m=re.match(r'^\s*⟦?([A-H])\s*[.)]\s+(.*)',clean(c))
            if m and (not lo or ord(m.group(1))==ord(lo[-1][0])+1) and (lo or m.group(1)=='A'): lo.append((m.group(1),fmt(m.group(2))))
        if len(lo)>=3:
            letters=[x[0] for x in lo]
            for k,it in enumerate(items):
                if it[0]=='gap' and len(it[1][1])==1 and it[1][1][0].strip(' ._') in letters:
                    st=it[1][0] if it[1][0].startswith('(') else ''
                    items[k]=('mcq',[st or f'({it[2]})',[x[1] for x in lo],letters.index(it[1][1][0].strip(' ._')),''],it[2])
        # split into sections by type
        title=' '.join(plain(x) for x in intro) or 'Questions'
        passage='<br>'.join(fmt(hide(x)) for x in pas) if pas else ''
        k=0
        while k<len(items):
            j=k
            while j<len(items) and items[j][0]==items[k][0]: j+=1
            nums=[it[2] for it in items[k:j]]
            sec={'type':items[k][0],'title':(f'Questions {nums[0]}–{nums[-1]}' if len(nums)>1 else f'Question {nums[0]}')+(': '+html.escape(title) if title and k==0 else ''),'items':[it[1] for it in items[k:j]],'nums':nums}
            if k==0 and passage: sec['passage']=passage
            secs.append(sec); k=j
    return secs,probs,skipped,cnt
if __name__=='__main__':
    for n in sys.argv[1:]:
        secs,probs,sk,cnt=build(n)
        nq=sum(len(s['items']) for s in secs)
        print(f'== {n}: {nq} items (parsed {cnt}), essay skipped {sk}, problems {len(probs)}')
        for p in probs[:12]: print('   ',p)
        json.dump(secs,open(f'/tmp/m/{n}.json','w'),ensure_ascii=False,indent=1)
