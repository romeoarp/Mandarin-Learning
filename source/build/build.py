# Builds ../web/index.html (+ strokes/, dict/, fonts/) from src.html and the data in build/.
# Run from source/:  python3 build/build.py
import re, json, sys, os, csv, collections, subprocess
sys.path.insert(0,'build')
import segm
from pypinyin import pinyin, Style
from mock import LISTEN, READ, RESP, STORY
from mock2 import PASS, DLG
from optfix import FIX as _OF
def _apply_fix():
  n=0
  def put(key,o):
    nonlocal n
    v=_OF.get(key) or _OF.get(key.rsplit('|',1)[0] if key.endswith('|None') else key)
    if v: assert len(v)==3,key; o[1:4]=v; n+=1
  for i,x in enumerate(LISTEN): put(f'LISTEN|{i}|None',x['opts'])
  for i,x in enumerate(READ): put(f'READ|{i}|None',x['opts'])
  for i,x in enumerate(RESP): put(f'RESP|{i}',x['opts'])
  for i,s in enumerate(STORY):
    for k,q in enumerate(s['qs']): put(f'STORY|{i}|{k}',q['opts'])
  for i,s in enumerate(PASS):
    for k,q in enumerate(s['qs']): put(f'PASS|{i}|{k}',q['opts'])
  for i,x in enumerate(DLG): put(f'DLG|{i}|None',x['opts'])
  print('option fixes',n,'of',len(_OF))
_apply_fix()
from grammar import G as GR
HAN=re.compile(r'[\u4e00-\u9fff]')
D='build/data/'

src=open('src.html').read()
raw=re.search(r'const RAW=`(.*?)`;',src,re.S).group(1)
RAWW=[]  # (h,p,m,lv)
lv='A2'
for l in raw.strip().split('\n'):
  l=l.strip()
  if not l: continue
  if l[0]=='#': lv=l[1:];continue
  h,p,m,e,et=l.split('|');RAWW.append((h,p,m,lv))
RAWI={h:i for i,(h,_,_,_) in reversed(list(enumerate(RAWW)))}

# ---------- TOCFL word list (official, 2023) ----------
LVMAP={'L0':'N','L1':'A1','L2':'A2','L3':'B1','L4':'B2','L5':'C'}
ORDLV=['N','A1','A2','B1','B2','C']
def expand(v): return v.replace('(','').replace(')','')
def short_en(s):
  s=re.split(r'<br>',s)[0]
  s=re.sub(r'^\S+ \[[^\]]*\] ','',s.strip())
  parts=[x.strip() for x in s.split('/') if x.strip() and not x.strip().startswith(('CL:','variant of','old variant','surname','see ','abbr.','also written','(Tw)','Taiwan pr.'))]
  out=''
  for x in parts:
    x=re.sub(r'\[[^\]]*\]','',x).strip()
    if not x: continue
    if len(out)+len(x)>58 and out: break
    out+=('; ' if out else '')+x
  return out[:70]
TROWS=[]
for r in csv.DictReader(open(D+'tocfl.csv',encoding='utf-8')):
  forms=[expand(v) for v in r['Traditional'].split('/')]
  pys=[x.strip() for x in r['Pinyin'].split('/')]
  var=[]
  try: var=json.loads(r['Variants']) if r['Variants'] else []
  except Exception: var=[]
  TROWS.append(dict(id=r['ID'],forms=forms,py=pys[0],var=var,pos=r['POS'],lv=LVMAP[r['ID'][:2]],en=short_en(r['Meaning'])))
# Indonesian glosses
IDG={}
for f in ['build/gloss.txt',D+'id_gloss.txt']:
  for l in open(f,encoding='utf-8'):
    if '|' in l:
      w,m=l.rstrip('\n').split('|',1);IDG.setdefault(w,m)
for h,p,m,lv in RAWW: IDG.setdefault(h,m)

# word table: RAW words keep ids 0..n-1; new words are appended in TOCFL order (append-only => stable ids)
TLV={}     # raw id -> official level
W2=[]      # [h,p,m,lv,pos]
W2I={}
FORMS={}   # any written form -> word key (h)
seenh=set(h for h,_,_,_ in RAWW)
HOMO={('還','hai'):'masih; lagi'}  # same characters, different reading from the app's own word
def pl(p):
  import unicodedata
  p=re.sub(r"[()\s'’]",'',p).replace('ü','v')
  return ''.join(c for c in unicodedata.normalize('NFD',p) if unicodedata.category(c)!='Mn').lower()
for r in TROWS:
  hit=next((f for f in r['forms'] if f in RAWI),None)
  if hit is not None:
    rp={pl(r['py'])}|{pl(v.get('Pinyin','')) for v in r['var']}
    if pl(RAWW[RAWI[hit]][1]) not in rp and (hit,pl(r['py'])) in HOMO:
      h=hit+'\u200b'  # keep a distinct key; display strips it
      W2I[h]=len(W2);W2.append([hit,r['py'],HOMO[(hit,pl(r['py']))],r['lv'],r['pos']]);continue
  if hit is not None:
    i=RAWI[hit]
    if i not in TLV or ORDLV.index(r['lv'])<ORDLV.index(TLV[i]): TLV[i]=r['lv']
    for f in r['forms']: FORMS.setdefault(f,hit)
    continue
  h=r['forms'][0]
  if h in W2I:
    for f in r['forms']: FORMS.setdefault(f,h)
    continue
  m=next((IDG[f] for f in r['forms'] if f in IDG),None)
  if m is None: m='EN: '+r['en'] if r['en'] else ''
  W2I[h]=len(W2);W2.append([h,r['py'],m,r['lv'],r['pos']])
  for f in r['forms']: FORMS.setdefault(f,h)
# 時代華語 1 (Modern Chinese 1) lessons
BOOKS=[('時代華語 1','Modern Chinese 1',json.load(open(D+'book1.json',encoding='utf-8'))),('時代華語 2','Modern Chinese 2',json.load(open(D+'book2.json',encoding='utf-8')))]
def wid(h):
  if ':' in h:  # 還:hai -> the entry with that reading
    h,want=h.split(':')
    for k,w in enumerate(W2):
      if w[0]==h and pl(w[1])==want: return len(RAWW)+k
    if h in RAWI and pl(RAWW[RAWI[h]][1])==want: return RAWI[h]
  if h in RAWI: return RAWI[h]
  k=FORMS.get(h)
  if k is not None: return RAWI[k] if k in RAWI else len(RAWW)+W2I[k]
  if h in W2I: return len(RAWW)+W2I[h]
  return None
from pyengine import py, py_word, add_tw, TW, plain, split_py
for h,p,m,lv in RAWW: add_tw(h,p)
for r in TROWS:
  for f,pp in zip(r['forms'],[r['py']]*len(r['forms'])):
    if len(r['forms'])==1: add_tw(f,pp)
  for v in r['var']:
    add_tw(expand(v.get('Traditional','')),v.get('Pinyin',''))
for _,_,BOOK in BOOKS:
 for b in BOOK:
  for h in b['w']:
    if wid(h) is None:
      W2I[h]=len(W2);W2.append([h,'',IDG.get(h,''),'X',''])
      FORMS.setdefault(h,h)
QCX={};_qskip=[]
for l in open(D+'qc_extra.txt',encoding='utf-8'):
  l=l.rstrip('\n')
  if not l: continue
  h,p,m,se,tr=l.split('|');assert h in se,l
  if wid(h) is not None or h in W2I: _qskip.append(h);continue
  W2I[h]=len(W2);W2.append([h,p.replace(' ',''),m,'QC','N']);FORMS.setdefault(h,h);QCX[h]=(se,tr)
print('qc extra',len(QCX),'skipped',_qskip)
for w in W2:
  if '(' in w[1]:
    full=re.sub(r'[()]','',w[1]);short=re.sub(r'\(.*?\)','',w[1])
    w[1]=full if split_py(full,len(w[0])) else short
segm.init([h for h,_,_,_ in RAWW]+[w[0] for w in W2])
for w in W2:
  if not w[1]: w[1]=py(w[0]).replace(' ','')
BK=[dict(t=t,en=en,ls=[dict(n=b['n'],t=b['t'],ti=b['ti'],w=list(dict.fromkeys(wid(h) for h in b['w']))) for b in BOOK]) for t,en,BOOK in BOOKS]
assert all(i is not None for B in BK for b in B['ls'] for i in b['w'])
print('words: raw',len(RAWW),'new',len(W2),'levels',collections.Counter(w[3] for w in W2),'raw-official',collections.Counter(TLV.values()))
print('no meaning',len([w for w in W2 if not w[2]]),'|'.join(w[0] for w in W2 if not w[2]))

# ---------- example sentences ----------
ex2={}
for l in open('build/ex2.txt').read().strip().split('\n'):
  a=l.split('|');assert len(a)==5,l;assert a[0] in a[1] and a[0] in a[3],l;ex2[a[0]]=a[1:]
expy=[]
for h,p,m,lv in RAWW:
  l=next(x for x in raw.strip().split('\n') if x.strip().startswith(h+'|'))
  _,_,_,e,et=l.strip().split('|')
  xs=[[e,et,py_word(e,h,p)]]
  if h in ex2:
    s1,t1,s2,t2=ex2[h];xs+=[[s1,t1,py_word(s1,h,p)],[s2,t2,py_word(s2,h,p)]]
  expy.append(xs)
# TBCL examples (Chinese only) for new words
TBX={}
for l in open(D+'tbcl_ex.tsv',encoding='utf-8'):
  k,ex=l.rstrip('\n').split('\t',1)
  sents=[s.strip().lstrip('.;；。 ') for s in re.split(r'(?<=[。！？])|\s/\s',ex) if s and s.strip().lstrip('.;；。 ')]
  for f in k.split('/'):
    TBX.setdefault(expand(f),sents)
EXID={}
for l in open(D+'ext_id.txt',encoding='utf-8'):
  if '|' in l:
    a,b=l.rstrip('\n').split('|',1);EXID[a]=b
EXT={}
for k,w in enumerate(W2):
  h=w[0];cand=TBX.get(h) or next((TBX[f] for f,v in FORMS.items() if v==h and f in TBX),None)
  if not cand: continue
  good=[s for s in cand if h in s and 4<=len(s)<=40 and not re.search(r'[A-Za-z「」]',s) and s[-1] in '。！？']
  if good: EXT[k]=[[s,py_word(s,h,w[1].lower() if not w[1][:1].isupper() else w[1]),EXID.get(s,'')] for s in good[:2]]
for h,(se,tr) in QCX.items():
  k=W2I[h];w=W2[k];EXT[k]=[[se,py_word(se,w[0],w[1]),tr]]
for l in open(D+'extra_ex.txt',encoding='utf-8'):
  l=l.rstrip('\n')
  if not l: continue
  h,se,tr=l.split('|');assert h in se,l
  k=W2I.get(h)
  if k is None and FORMS.get(h) in W2I: k=W2I[FORMS[h]]
  if k is None or k in EXT: continue
  w=W2[k];EXT[k]=[[se,py_word(se,w[0],w[1].lower() if not w[1][:1].isupper() else w[1]),tr]]
print('examples for new words',len(EXT))

# ---------- listening / reading banks ----------
L=[dict(l=[[s,z,py(z),i] for s,z,i in it['lines']],q=it['q'],qp=py(it['q']),qi=it['qi'],o=it['opts'],op=[py(o) for o in it['opts']],ex=it['ex']) for it in LISTEN]
P=[dict(s=list(it['s'])+[py(it['s'][1])],o=it['opts'],op=[py(o) for o in it['opts']],ex=it['ex']) for it in RESP]
R=[dict(t=it['t'],tp=py(it['t']),ti=it['ti'],q=it['q'],qp=py(it['q']),o=it['opts'],op=[py(o) for o in it['opts']],ex=it['ex']) for it in READ]
ST=[dict(lv=s['lv'],title=s['title'],v=s['v'],t=s['t'],tp=py(s['t']),ti=s['ti'],qs=[dict(q=q['q'],qp=py(q['q']),qi=q['qi'],o=q['opts'],op=[py(o) for o in q['opts']],ex=q['ex']) for q in s['qs']]) for s in STORY]
PS=[dict(lv=s['lv'],t=s['t'],tp=py(s['t']),ti=s['ti'],qs=[dict(q=q['q'],qp=py(q['q']),qi=q['qi'],o=q['opts'],op=[py(o) for o in q['opts']],ex=q['ex']) for q in s['qs']]) for s in PASS]
DL=[dict(lv=d['lv'],l=[[s,z,py(z),''] for s,z in d['lines']],q=d['q'],qp=py(d['q']),qi=d['qi'],o=d['opts'],op=[py(o) for o in d['opts']],ex=d['ex']) for d in DLG]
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

# ---------- segmentation + glosses for tap-to-look-up ----------
TX=set()
for xs in expy: TX.update(x[0] for x in xs)
for xs in EXT.values(): TX.update(x[0] for x in xs)
for it in L+DL: TX.update([z for _,z,_,_ in it['l']]+[it['q']]+it['o'])
for it in P: TX.update([it['s'][1]]+it['o'])
for it in R: TX.update([it['t'],it['q']]+it['o'])
for s in ST+PS:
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
CEDEN={}
for l in open('node_modules/hanzi/lib/data/cedict_ts.u8.js',encoding='utf-8'):
  m=re.match(r'(\S+) \S+ \[([^\]]+)\] /(.*)/',l)
  if m and m.group(1) not in CEDEN:
    d=[x for x in m.group(3).split('/') if not x.startswith(('variant of','old variant','surname','CL:','see '))]
    if d: CEDEN[m.group(1)]=d[0][:60]
for w in W2:
  if not w[2] and w[0] in CEDEN: w[2]='EN: '+CEDEN[w[0]]
miss=[w for w in GLW if w not in vocab and w not in GLS]
for w in miss:
  if w in IDG: GLS[w]=IDG[w]
  elif w in CEDEN: GLS[w]='EN: '+CEDEN[w]
print('gloss missing',len([w for w in miss if w not in GLS]))
GL={w:[py(w),m] for w,m in GLS.items()}
# per-character meanings
CHM={}
for l in open('build/chars.txt',encoding='utf-8'):
  if '|' in l:
    c,m=l.rstrip('\n').split('|',1);CHM.setdefault(c,m)
for w,m in list(GLS.items())+list(IDG.items()):
  if len(w)==1 and not m.startswith('EN:'): CHM.setdefault(w,m)
MMAH={};RADOF={}
for l in open(D+'charrad.tsv',encoding='utf-8'):
  c,r,d=l.rstrip('\n').split('\t');MMAH[c]=d;RADOF[c]=r
allw=set(vocab)|set(GLS)|set(w[0] for w in W2)
CH={}
for w in sorted(allw):
  for c in w:
    if HAN.search(c) and c not in CH: CH[c]=[py(c),CHM.get(c,'')]
for c in CH:
  if not CH[c][1]:
    if c in CEDEN: CH[c][1]='EN: '+CEDEN[c]
    elif MMAH.get(c): CH[c][1]='EN: '+MMAH[c][:60]
print('chars',len(CH),'chars without ID meaning',sum(1 for v in CH.values() if v[1].startswith('EN:')))
WPY={w:py(w) for w in vocab}

# ---------- radicals ----------
RAD=[];RNO={}
for l in open(D+'radicals.txt',encoding='utf-8'):
  no,r,v,p,st,m=l.rstrip('\n').split('|');no=int(no);RAD.append([no,r,v,p,int(st),m,''])
  RNO[r]=no
  for x in re.sub(r'\(.*?\)','',v): RNO.setdefault(x,no)
for k,v in {'巳':49,'⺊':25,'母':80,'氺':85,'虎':141,'耂':125,'肀':129,'黄':201,'丬':90,'乛':5,'旡':71,'民':83,'卤':197,'黾':205,'龟':213,'齐':210,'麦':199,'兀':43,'刁':18,'⺀':15,'⺈':18}.items(): RNO.setdefault(k,v)
# characters per radical, ordered by the level where they first appear
firstlv={}
for i,(h,p,m,lv) in enumerate(RAWW):
  for c in h: firstlv.setdefault(c,ORDLV.index(TLV.get(i,'A2')) if TLV.get(i,'A2') in ORDLV else 3)
for w in W2:
  for c in w[0]: firstlv.setdefault(c,ORDLV.index(w[3]) if w[3] in ORDLV else 2)
byr=collections.defaultdict(list)
for c in sorted(firstlv,key=lambda c:(firstlv[c],c)):
  r=RADOF.get(c)
  if r in RNO: byr[RNO[r]].append(c)
for row in RAD: row[6]=''.join(byr.get(row[0],[]))
print('radical chars',sum(len(v) for v in byr.values()))

# ---------- assemble ----------
W2S='\n'.join('|'.join(str(x).replace('|','/').replace('\n',' ') for x in w) for w in W2)
data='const EXX='+json.dumps(expy,ensure_ascii=False)+';\nconst LIS='+json.dumps(L,ensure_ascii=False)+';\nconst REA='+json.dumps(R,ensure_ascii=False)+';\nconst RSP='+json.dumps(P,ensure_ascii=False)+';'
data+='\nconst W2RAW='+json.dumps(W2S,ensure_ascii=False)+';\nconst TLV='+json.dumps(TLV)+';\nconst EXT='+json.dumps(EXT,ensure_ascii=False)+';'
data+='\nconst BOOKS='+json.dumps(BK,ensure_ascii=False)+';\nconst RAD='+json.dumps(RAD,ensure_ascii=False)+';'
data+='\nconst PSG='+json.dumps(PS,ensure_ascii=False)+';\nconst DLG='+json.dumps(DL,ensure_ascii=False)+';'
import sayfix
_allc=set(''.join(h for h,*_ in RAWW)+''.join(w[0] for w in W2)+''.join(CH.keys()))
_SUB=sayfix.build_subs(_allc);SAYFIX={}
def _sf(h,p):
  if h in SAYFIX or '一' in h or '不' in h or not any(c in sayfix.POLY or c in sayfix.AUTO for c in h): return
  sy=split_py(p.replace(' ',''),len(h)) if len(h)>1 else [p.split()[0]] if p else None
  r=sayfix.fix(h,sy,_SUB)
  if r: SAYFIX[h]=r
for h,p,*_ in RAWW: _sf(h,p)
for w in W2: _sf(w[0],w[1])
for w,v in GL.items(): _sf(w,v[0])
for c,v in CH.items():
  if v[0]: _sf(c,v[0].split()[0] if ' ' in v[0] else v[0])
_dup={}
for h,p in [(h,p) for h,p,*_ in RAWW]+[(w[0],w[1]) for w in W2]: _dup.setdefault(h,set()).add(p.replace(' ','').lower())
for h,ps in _dup.items():
  if len(ps)>1:
    SAYFIX.pop(h,None)
    for p in ps:
      sy=split_py(p,len(h)) if len(h)>1 else [p]
      r=sayfix.fix(h,sy,_SUB)
      if r: SAYFIX[h+'@'+p]=r
    print('heteronym words',h,{k:v for k,v in SAYFIX.items() if k.startswith(h+'@')})
# sentence level: replace only polyphones whose reading here differs from the bare-character default
from pyengine import syl as _syl
from pypinyin import pinyin as _pp
_dflt={}
def _sfs(t):
  if not t or len(t)<4 or t in SAYFIX: return
  try: out=_syl(t)
  except Exception: return
  ch=False;res=[]
  for c,p,hz in out:
    if hz and c in sayfix.POLY and c not in '一不' and sayfix.tone(p):
      d=_dflt.get(c) or _dflt.setdefault(c,_pp(c)[0][0])
      if p!=d and p in _SUB and _SUB[p]!=c: res.append(_SUB[p]);ch=True;continue
    res.append(c)
  if ch: SAYFIX[t]=''.join(res)
_n0=len(SAYFIX)
for k,v in EXT.items():
  for x in v: _sfs(x[0])
for h,p,m,lv in RAWW: pass
for t in set(re.findall(r'[\u4e00-\u9fff][^"`|\n]{3,200}?[。？！]', data)): _sfs(t)
print('sentence sayfix',len(SAYFIX)-_n0)
print('sayfix',len(SAYFIX),[(k,SAYFIX[k]) for k in ['房間','銀行','長大','重新','還','快樂','音樂','覺得','睡覺','頭髮'] if k in SAYFIX])
data+='\nconst SAYFIX='+json.dumps(SAYFIX,ensure_ascii=False)+';'
data+='\nconst CH='+json.dumps(CH,ensure_ascii=False)+';\nconst WPY='+json.dumps(WPY,ensure_ascii=False)+';'
data+='\nconst STO='+json.dumps(ST,ensure_ascii=False)+';'
data+='\nconst SEG='+json.dumps(SEG,ensure_ascii=False)+';\nconst GL='+json.dumps(GL,ensure_ascii=False)+';'
data+='\nconst GRM='+json.dumps(GG,ensure_ascii=False)+';'
data=data.replace('<','\\u003c')

# light-dark() -> explicit variables, so older Android WebViews (no light-dark support) still get colours
css_vars={}
def ld(m):
  k='--ld%d'%len(css_vars);css_vars[k]=(m.group(1).strip(),m.group(2).strip());return 'var(%s)'%k
def ldfix(s):
  return re.sub(r'light-dark\(([^,()]+(?:\([^()]*\))?),\s*([^()]+(?:\([^()]*\))?)\)',ld,s)
style=re.search(r'<style>(.*?)</style>',src,re.S)
css=ldfix(style.group(1))
lightv=';'.join(f'{k}:{a}' for k,(a,b) in css_vars.items());darkv=';'.join(f'{k}:{b}' for k,(a,b) in css_vars.items())
css=(f':root{{{lightv}}}:root[data-theme=dark]{{{darkv}}}@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{{darkv}}}}}')+css
assert 'light-dark(' not in css
out=src.replace(style.group(1),css)
out=out.replace('/*DATA*/',data).replace('<!--HW-->','<script>'+open('build/hanzi-writer.min.js').read()+'</script>')
assert '/*DATA*/' not in out
WEB='../web/'
os.makedirs(WEB,exist_ok=True)

# ---------- offline fonts (subset to the characters the app uses) ----------
FSRC='build/fonts_src/'
FONTS=[('NotoSansTC-Regular.otf','https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/SubsetOTF/TC/NotoSansTC-Regular.otf','zh-sans-400'),
       ('NotoSansTC-Bold.otf','https://raw.githubusercontent.com/notofonts/noto-cjk/main/Sans/SubsetOTF/TC/NotoSansTC-Bold.otf','zh-sans-700'),
       ('NotoSerifTC-SemiBold.otf','https://raw.githubusercontent.com/notofonts/noto-cjk/main/Serif/SubsetOTF/TC/NotoSerifTC-SemiBold.otf','zh-serif-600'),
       ('LXGWWenKaiTC-Regular.ttf','https://raw.githubusercontent.com/lxgw/LxgwWenkaiTC/main/fonts/TTF/LXGWWenKaiTC-Regular.ttf','zh-kai-400')]
os.makedirs(FSRC,exist_ok=True);os.makedirs(WEB+'fonts',exist_ok=True)
chars=sorted(set(re.findall(r'[\u2e80-\u9fff\u3000-\u303f\uff00-\uffef]',out)))
open(FSRC+'chars.txt','w').write(''.join(chars))
for fn,url,name in FONTS:
  if not os.path.exists(FSRC+fn): subprocess.run(['curl','-sSfL','-o',FSRC+fn,url],check=True)
  subprocess.run([sys.executable,'-m','fontTools.subset',FSRC+fn,'--text-file='+FSRC+'chars.txt','--flavor=woff2','--layout-features=*','--output-file='+WEB+'fonts/'+name+'.woff2'],check=True)
JK='build/fonts_src/jakarta/'
if not os.path.isdir(JK):
  os.makedirs(JK);subprocess.run('cd build/fonts_src && npm pack @fontsource/plus-jakarta-sans@5 --silent && tar xzf fontsource-plus-jakarta-sans-*.tgz -C jakarta --strip-components=1',shell=True,check=True)
for wt in (400,600,800):
  import shutil;shutil.copy(JK+f'files/plus-jakarta-sans-latin-{wt}-normal.woff2',WEB+f'fonts/jakarta-{wt}.woff2')
print('font chars',len(chars))

open(WEB+'index.html','w').write(out)

# ---------- stroke order data, split in 16 files ----------
HWD='node_modules/hanzi-writer-data/'
if os.path.isdir(HWD):
  han=sorted(set(re.findall(r'[\u4e00-\u9fff]',out)));chk={k:{} for k in range(16)}
  for c in han:
    p=HWD+c+'.json'
    if os.path.exists(p):
      d=json.load(open(p));chk[ord(c)%16][c]={'strokes':d['strokes'],'medians':d['medians'],'radStrokes':d.get('radStrokes',[])}
  os.makedirs(WEB+'strokes',exist_ok=True)
  for k,v in chk.items(): json.dump(v,open(WEB+f'strokes/s{k}.json','w'),ensure_ascii=False,separators=(',',':'))
  print('strokes chars',sum(len(v) for v in chk.values()))

# ---------- offline dictionary (CC-CEDICT, traditional), split by first character ----------
from pyengine import num2mark
DC=collections.defaultdict(list);seen=set()
IDALL={w:m for w,m in list(IDG.items())+list(GLS.items()) if m and not m.startswith('EN:')}
for w in W2:
  if w[2] and not w[2].startswith('EN:'): IDALL.setdefault(w[0],w[2])
idused=set();NID=[0]
for l in open('node_modules/hanzi/lib/data/cedict_ts.u8.js',encoding='utf-8'):
  m=re.match(r'(\S+) \S+ \[([^\]]+)\] /(.*)/',l)
  if not m: continue
  t,p,d=m.groups()
  if not HAN.match(t[0]): continue
  ds=[x for x in d.split('/') if x and not x.startswith(('CL:','old variant','see also'))]
  if not ds: continue
  pm=' '.join(num2mark(x) for x in p.split())
  key=(t,pm)
  if key in seen: continue
  seen.add(key);mm='; '.join(ds)[:160]
  if len(t)>1 and t in IDALL and t not in idused: mm=IDALL[t];idused.add(t);NID[0]+=1
  elif len(t)==1 and t in CH and CH[t][1] and not CH[t][1].startswith('EN:') and plain(CH[t][0])==plain(pm.replace(' ','')) and t not in idused: mm=CH[t][1];idused.add(t);NID[0]+=1
  DC[ord(t[0])%32].append(t+'\t'+pm+'\t'+mm)
os.makedirs(WEB+'dict',exist_ok=True)
for k in range(32): json.dump(DC[k],open(WEB+f'dict/d{k}.json','w'),ensure_ascii=False,separators=(',',':'))
print('dict id',NID[0]);print('dict entries',sum(len(v) for v in DC.values()))
print('index.html',len(out.encode())//1024,'KB')
