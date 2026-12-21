import re, json, sys
sys.path.insert(0,'build')
from pypinyin import pinyin, Style, load_phrases_dict
from mock import LISTEN, READ, RESP, STORY
from grammar import G as GR
load_phrases_dict({'垃圾':[['lè'],['sè']],'星期':[['xīng'],['qí']],'到期':[['dào'],['qí']],'一期':[['yì'],['qí']],'消息':[['xiāo'],['xí']],'認識':[['rèn'],['shì']],'時候':[['shí'],['hòu']],'朋友':[['péng'],['yǒu']],'東西':[['dōng'],['xī']],'衣服':[['yī'],['fú']],'休息':[['xiū'],['xí']],'意思':[['yì'],['si']],'這麼':[['zhè'],['me']],'什麼':[['shén'],['me']],'怎麼':[['zěn'],['me']],'教書':[['jiāo'],['shū']],'星期日':[['xīng'],['qí'],['rì']],'星期一':[['xīng'],['qí'],['yī']],'星期三':[['xīng'],['qí'],['sān']],'這個':[['zhè'],['ge']],'那個':[['nà'],['ge']],'哪個':[['nǎ'],['ge']],'下星期三':[['xià'],['xīng'],['qí'],['sān']]})
PUN={'，':',','。':'.','？':'?','！':'!','、':',','：':':','——':' —','；':';','「':'“','」':'”'}
T4='àèìòùǜ'
def tone(s):
  for i,g in enumerate(['āēīōūǖ','áéíóúǘ','ǎěǐǒǔǚ','àèìòùǜ']):
    if any(c in g for c in s):return i+1
  return 0
def syl(text):
  out=[]  # list of (src, py, iscn)
  for ch,p in zip(text,pinyin(text,style=Style.TONE,errors=lambda x:[[c] for c in x])):
    pass
  res=pinyin(text,style=Style.TONE,errors=lambda x:list(x))
  # pinyin returns one item per char for chinese, per char for errors via list(x)
  chars=list(text)
  assert len(res)==len(chars),(text,len(res),len(chars))
  for c,p in zip(chars,res):
    out.append([c,p[0],bool(re.match(r'[一-鿿]',c))])
  for i,(c,p,cn) in enumerate(out):
    if c=='得' and not (i+1<len(out) and out[i+1][0]=='到'): out[i][1]='de'
  for i,(c,p,cn) in enumerate(out):
    nxt=out[i+1] if i+1<len(out) else None
    if c=='不' and nxt and nxt[2] and tone(nxt[1])==4: out[i][1]='bú'
    if c=='一' and nxt and nxt[2]:
      prev=out[i-1][0] if i else ''
      if (prev and prev in '第十') or nxt[0] in '月號': continue
      out[i][1]='yí' if tone(nxt[1])==4 else 'yì'
  return out
def render(parts):
  s=''
  for c,p,cn in parts:
    if cn: s+=(' ' if s and not s.endswith(' ') else '')+p
    elif c in PUN: s+=PUN[c]
    elif c==' ': s+=' '
    else:
      # latin/digits: add space before if previous was chinese syllable
      if s and re.search(r'[a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]$',s) and not re.match(r'[\w]',s[-1:] or '') : s+=' '
      s+=c
  s=re.sub(r'\s+',' ',s).strip()
  s=re.sub(r'([,.?!:;”])(?=\S)',r'\1 ',s)
  return s
def py(text): return re.sub(r'([a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü])([A-Z0-9])',r'\1 \2',render(syl(text)))
def py_word(sent,word,wp):
  if word not in sent: return py(sent)
  a,b=sent.split(word,1)
  pa,pb=py(a),py(b)
  r=(pa+' ' if pa and not re.search(r'[“]$',pa) else pa)+wp
  if pb: r+=('' if pb[0] in ',.?!:;' else ' ')+pb
  return r
src=open('src.html').read()
raw=re.search(r'const RAW=`(.*?)`;',src,re.S).group(1)
ex2={}
for l in open('build/ex2.txt').read().strip().split('\n'):
  a=l.split('|');assert len(a)==5,l;assert a[0] in a[1] and a[0] in a[3],l;ex2[a[0]]=a[1:]
expy=[]
for l in raw.strip().split('\n'):
  l=l.strip()
  if not l or l[0]=='#':continue
  h,p,m,e,et=l.split('|')
  xs=[[e,et,py_word(e,h,p)]]
  if h in ex2:
    s1,t1,s2,t2=ex2[h];xs+= [[s1,t1,py_word(s1,h,p)],[s2,t2,py_word(s2,h,p)]]
  else: print('missing ex2',h)
  expy.append(xs)
L=[dict(l=[[s,z,py(z),i] for s,z,i in it['lines']],q=it['q'],qp=py(it['q']),qi=it['qi'],o=it['opts'],op=[py(o) for o in it['opts']],ex=it['ex']) for it in LISTEN]
P=[dict(s=list(it['s'])+[py(it['s'][1])],o=it['opts'],op=[py(o) for o in it['opts']],ex=it['ex']) for it in RESP]
R=[dict(t=it['t'],tp=py(it['t']),ti=it['ti'],q=it['q'],qp=py(it['q']),o=it['opts'],op=[py(o) for o in it['opts']],ex=it['ex']) for it in READ]
data='const EXX='+json.dumps(expy,ensure_ascii=False)+';\nconst LIS='+json.dumps(L,ensure_ascii=False)+';\nconst REA='+json.dumps(R,ensure_ascii=False)+';\nconst RSP='+json.dumps(P,ensure_ascii=False)+';'
GG=[]
for g in GR:
  qs=[]
  for q in g['q']:
    if q[0]=='F':
      full=q[1].replace('＿',q[2][0]);qs.append(dict(k='f',s=q[1],full=full,sp=py(full),o=q[2],tr=q[3]))
    else:
      ch,tr,bad,alt,p=q;c=ch.split('|');s=''.join(c)+p
      assert all(b!=s for b in bad),s
      for b in bad: assert b.endswith(p),b
      qs.append(dict(k='o',c=c,s=s,sp=py(s),p=p,tr=tr,bad=bad,alt=alt))
  GG.append(dict(id=g['id'],lv=g['lv'],t=g['t'],ti=g['ti'],f=g['f'],ex=g['ex'],ok=g['ok'],okp=py(g['ok']),ng=g['ng'],q=qs))
ST=[dict(lv=s['lv'],title=s['title'],v=s['v'],t=s['t'],tp=py(s['t']),ti=s['ti'],qs=[dict(q=q['q'],qp=py(q['q']),qi=q['qi'],o=q['opts'],op=[py(o) for o in q['opts']],ex=q['ex']) for q in s['qs']]) for s in STORY]
import segm
segm.init([l.split('|')[0] for l in raw.strip().split('\n') if l.strip() and l.strip()[0]!='#'])
HAN=re.compile(r'[\u4e00-\u9fff]')
TX=set()
for xs in expy: TX.update(x[0] for x in xs)
for it in L: TX.update([z for _,z,_,_ in it['l']]+[it['q']]+it['o'])
for it in P: TX.update([it['s'][1]]+it['o'])
for it in R: TX.update([it['t'],it['q']]+it['o'])
for s in ST:
  TX.add(s['t'])
  for q in s['qs']: TX.update([q['q']]+q['o'])
for g in GG:
  TX.update([g['ok']])
  for q in g['q']: TX.add(q['full'] if q['k']=='f' else q['s'])
ENC='123456789abcdefghijklmnopqrstuvwxyz'
SEG={};GLW=set()
for t in TX:
  toks=segm.seg(t);assert ''.join(toks)==t
  SEG[t]=''.join(ENC[min(len(x),35)-1] for x in toks)
  GLW.update(x for x in toks if HAN.search(x))
vocab=set(segm.VOC)
GLS={}
for l in open('build/gloss.txt',encoding='utf-8'):
  if '|' in l:
    w,m=l.rstrip('\n').split('|',1);GLS[w]=m
miss=[w for w in GLW if w not in vocab and w not in GLS]
print('gloss missing',len(miss),' '.join(miss))
CED={}
for l in open('node_modules/hanzi/lib/data/cedict_ts.u8.js',encoding='utf-8'):
  m=re.match(r'(\S+) \S+ \[([^\]]+)\] /(.*)/',l)
  if m and m.group(1) not in CED:
    d=[x for x in m.group(3).split('/') if not x.startswith(('variant of','old variant','surname','CL:','see '))]
    if d: CED[m.group(1)]=d[0][:60]
for w in miss:
  if w in CED: GLS[w]='EN: '+CED[w]
GL={w:[py(w),m] for w,m in GLS.items()}
CHM={}
for w,m in GLS.items():
  if len(w)==1: CHM[w]=m
for l in open('build/chars.txt',encoding='utf-8'):
  if '|' in l:
    c,m=l.rstrip('\n').split('|',1)
    if c not in CHM: CHM[c]=m
allw=set(vocab)|set(GLS)
CH={}
for w in allw:
  for c in w:
    if HAN.search(c) and c not in CH: CH[c]=[py(c),CHM.get(c,'')]
for c in CH:
  if not CH[c][1] and c in CED: CH[c][1]='EN: '+CED[c]
print('chars no meaning',[c for c in CH if not CH[c][1]])
WPY={w:py(w) for w in vocab}
data+='\nconst CH='+json.dumps(CH,ensure_ascii=False)+';\nconst WPY='+json.dumps(WPY,ensure_ascii=False)+';'
data+='\nconst STO='+json.dumps(ST,ensure_ascii=False)+';'
data+='\nconst SEG='+json.dumps(SEG,ensure_ascii=False)+';\nconst GL='+json.dumps(GL,ensure_ascii=False)+';'
data+='\nconst GRM='+json.dumps(GG,ensure_ascii=False)+';'
data=data.replace('<','\\u003c')
out=src.replace('/*DATA*/',data).replace('<!--HW-->','<script>'+open('build/hanzi-writer.min.js').read()+'</script>')
assert out!=src
open('../web/index.html','w').write(out)
import os
HWD='node_modules/hanzi-writer-data/'
if os.path.isdir(HWD):
  han=sorted(set(re.findall(r'[\u4e00-\u9fff]',out)));chk={k:{} for k in range(16)}
  for c in han:
    p=HWD+c+'.json'
    if os.path.exists(p):
      d=json.load(open(p));chk[ord(c)%16][c]={'strokes':d['strokes'],'medians':d['medians'],'radStrokes':d.get('radStrokes',[])}
  os.makedirs('../web/strokes',exist_ok=True)
  for k,v in chk.items(): json.dump(v,open(f'../web/strokes/s{k}.json','w'),ensure_ascii=False,separators=(',',':'))
  print('strokes chars',sum(len(v) for v in chk.values()))
print(len(expy)); [print(x[1][2]) for x in expy[:6]]; print(L[5]['l'][0][2]); print(R[3]['tp']); print(R[9]['tp'])
