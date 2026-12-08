"""Sửa tay vài chỗ định dạng lỗi trong văn bản đánh dấu (chạy sau docx2m.py)."""
import re,glob,os,sys
D=sys.argv[1] if len(sys.argv)>1 else 'tools/raw/fulltest/marked'
for p in glob.glob(D+'/*.txt'):
    s=open(p).read(); s2=re.sub(r'\b([A-H])⟦\. ',r'⟦\1. ',s)
    if s2!=s: open(p,'w').write(s2)
def sub(f,a,b,regex=False):
    p=f'{D}/{f}'; s=open(p).read()
    s2=re.sub(a,b,s,flags=re.M) if regex else s.replace(a,b)
    if s2==s: print('patch not applied:',f,a[:40])
    open(p,'w').write(s2)
# 29: đáp án phần từ loại nằm ở khối ANSWERS riêng → chèn vào câu
p=f'{D}/29-GV.txt'; s=open(p).read().split('\n')
al=[l for l in s if l.startswith('29. ⟦')]
if al:
    ans=dict(re.findall(r'(\d+)\.\s*⟦([^⟧]+)⟧',al[0])); out=[]
    for l in s:
        if l.strip()=='ANSWERS' or l.startswith('29. ⟦'): continue
        m=re.match(r'^(\d+)\.',l)
        if m and m.group(1) in ans and '(' in l and '⟦' not in l: l=re.sub(r'_{3,}','⟦'+ans[m.group(1)]+'⟧',l,count=1)
        out.append(l)
    open(p,'w').write('\n'.join(out))
sub('29-GV.txt',r'^1\. to give something to somebody','(1) to give something to somebody',True)
sub('34-GV.txt',r'^6\. sign out \t','6. A. sign out \t',True)
sub('34-GV.txt',r'^A\.a-d-b-c-e','A. a-d-b-c-e',True)
sub('35-GV.txt','B he has played','B. he has played')
sub('37-GV.txt',r'^A read\t','A. read\t',True)
