"""Sinh data/fulltest/FT-NN.js + index.js từ văn bản đã đánh dấu (tools/raw/fulltest/marked/NN-GV.txt, NN-HS.txt).
Chạy: python3 -I tools/fulltest/make_site.py   (từ thư mục gốc repo)"""
import sys,os,json,re,shutil,html
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import build as B
from parse import plain,clean,strip_u,fmt,lines_of
SRC='tools/raw/fulltest/marked'; OUT='data/fulltest'
# Đề có phần nghe nhưng Drive không có audio: 04, 07, 26, 32. Đề 24 trùng đề 39 (Bến Tre).
EXCLUDE={'04':'có phần nghe, không có audio','07':'có phần nghe, không có audio','26':'có phần nghe, không có audio','32':'có phần nghe, không có audio','24':'trùng nội dung đề 39'}
B.__dict__['GVDIR']=SRC
os.makedirs(OUT+'/img',exist_ok=True)
srcs=sorted({f[:2] for f in os.listdir(SRC) if re.match(r'\d\d-GV\.txt',f)})
idx={}; k=0; mapping={}
PROV={}
for fo in json.load(open('tools/raw/fulltest/manifest.json')):
    m=re.match(r'\s*(\d+)\.\s*(.+?)(\(\d\))?$',fo['title'])
    if m: PROV[f"{int(m.group(1)):02d}"]=__import__("unicodedata").normalize("NFC",m.group(2).strip())
for n in srcs:
    if n in EXCLUDE: continue
    k+=1; code=f'FT-{k:02d}'
    secs,probs,sk,cnt=B.build(n,SRC)
    g=f'{SRC}/{n}-GV.txt'; h=f'{SRC}/{n}-HS.txt'
    if open(g).read().count('⟦')<open(h).read().count('⟦'): g,h=h,g
    raw=open(g).read()
    m=re.search(r'Thời gian làm bài:?\s*(\d+)\s*phút',raw+open(h).read()); mins=int(m.group(1)) if m else 60
    practice=[]
    for s in secs:
        if s['type']=='gap':
            for it in s['items']:
                it[0]=re.sub(r'(?:_{3,}|…{2,}|\.{4,})',"___",it[0])
                it[0]=re.sub(r'___(\s*___)+','___',it[0])
        sec={'type':s['type'],'title':s['title'],'items':s['items']}
        if s.get('passage'): sec['passage']=s['passage']
        practice.append(sec)
        for im in re.findall(r'data/fulltest/img/([^"\\\\]+)',json.dumps(s,ensure_ascii=False)):
            shutil.copy(f'{SRC}/media/{im}',f'{OUT}/img/{im}')
    nq=sum(len(s['items']) for s in practice)
    L={'code':code,'title':f'Practice Full Test {k}','sub':f'Đề thi vào lớp 10 · {nq} câu chấm tự động · {mins} phút. Làm trực tiếp trên web, nộp bài là có điểm.','listening':True,'fulltest':True,
       'crumb':'Practice Full Test','tabK':'FULL TEST','tabName':'Làm đề','phase':'Practice Full Test','minutes':mins,'practice':practice}
    # câu viết đoạn văn: đưa sang tab Viết (không chấm tự động, nộp cho giáo viên)
    ls=lines_of(g)
    for i,l in enumerate(ls):
        if B.ESSAY.search(plain(l)):
            pr=[];mo=[];mode='p'
            for x in ls[i:i+40]:
                px=plain(x)
                if re.search(r'HẾT|The end',px): break
                if re.match(r'^(GỢI Ý|Bài mẫu|Sample|Suggested)',px,re.I): mode='m'; continue
                if re.match(r'^DỊCH',px): break
                if px: (pr if mode=='p' else mo).append(fmt(x))
            pv=PROV.get(n,'')
            if pv: pr=[re.sub(re.escape(pv),'your province',x,flags=re.I) for x in pr]
            L['writing']={'tab':'Viết đoạn văn','title':'Viết đoạn văn (giáo viên chấm)','lead':'Phần này không chấm tự động. Em viết bài rồi bấm Nộp để gửi cho giáo viên.','prompt':'<br>'.join(pr[:14]),'words':(lambda m:m.group(1)+'–'+m.group(2) if m else '100–120')(re.search(r'(\d{2,3})\s*[-–]\s*(\d{2,3})\s*words',' '.join(pr)))}
            if mo: L['writing']['model']='<br>'.join(mo)
            break
    open(f'{OUT}/{code}.js','w').write('window.LESSON='+json.dumps(L,ensure_ascii=False)+';\n')
    idx[code]={'title':L['title'],'n':nq,'min':mins}
    mapping[code]=n
    print(code,'<- đề',n,nq,'câu',mins,'phút',('viết' if 'writing' in L else ''),probs if probs else '')
open(f'{OUT}/index.js','w').write('window.IVY_FULLTEST='+json.dumps(idx,ensure_ascii=False)+';\n')
json.dump({'map':mapping,'excluded':EXCLUDE},open('tools/fulltest/mapping.json','w'),ensure_ascii=False,indent=1)
