# Pinyin for Taiwan Mandarin.
# Word readings come first from the TOCFL list and the app's own word list (Taiwan
# standard), then CC-CEDICT when pypinyin picks a reading CEDICT does not know for that
# word (e.g. 還書 huán, 乾淨 gān, 銀行 háng), then pypinyin. Tone sandhi for 一 and 不.
import re, unicodedata
from pypinyin import pinyin, Style, load_phrases_dict
import segm

load_phrases_dict({'垃圾':[['lè'],['sè']],'星期':[['xīng'],['qí']],'到期':[['dào'],['qí']],'一期':[['yì'],['qí']],'消息':[['xiāo'],['xí']],'認識':[['rèn'],['shì']],'時候':[['shí'],['hòu']],'朋友':[['péng'],['yǒu']],'東西':[['dōng'],['xī']],'衣服':[['yī'],['fú']],'休息':[['xiū'],['xí']],'意思':[['yì'],['si']],'這麼':[['zhè'],['me']],'什麼':[['shén'],['me']],'怎麼':[['zěn'],['me']],'教書':[['jiāo'],['shū']],'星期日':[['xīng'],['qí'],['rì']],'星期一':[['xīng'],['qí'],['yī']],'星期三':[['xīng'],['qí'],['sān']],'這個':[['zhè'],['ge']],'那個':[['nà'],['ge']],'哪個':[['nǎ'],['ge']],'下星期三':[['xià'],['xīng'],['qí'],['sān']],'長頭髮':[['cháng'],['tóu'],['fǎ']],'長髮':[['cháng'],['fǎ']]})

PUN={'，':',','。':'.','？':'?','！':'!','、':',','：':':','——':' —','；':';','「':'“','」':'”','『':'“','』':'”','（':'(','）':')','…':'…'}
HAN=re.compile(r'[\u4e00-\u9fff]')
MARKS={'a':'āáǎà','e':'ēéěè','i':'īíǐì','o':'ōóǒò','u':'ūúǔù','v':'ǖǘǚǜ'}
def tone(s):
  for i,g in enumerate(['āēīōūǖ','áéíóúǘ','ǎěǐǒǔǚ','àèìòùǜ']):
    if any(c in g for c in s): return i+1
  return 0
def plain(s):
  s=s.replace('ü','v').replace('Ü','v')
  out=''
  for c in unicodedata.normalize('NFC',s):
    d=unicodedata.normalize('NFD',c)
    b=d[0]
    if b=='u' and '\u0308' in d: b='v'
    out+=b
  return out.lower()
def num2mark(s):
  s=s.lower().replace('u:','v')
  m=re.match(r'^([a-zv]+)([1-5])$',s)
  if not m: return s.replace('v','ü')
  b,t=m.group(1),int(m.group(2))
  if t==5: return b.replace('v','ü')
  for v in ['a','e']:
    if v in b: i=b.index(v);break
  else:
    i=b.index('ou') if 'ou' in b else max((k for k,c in enumerate(b) if c in 'aeiouv'),default=-1)
  if i<0: return b
  return (b[:i]+MARKS[b[i]][t-1]+b[i+1:]).replace('v','ü')

CED={}
SYL={'r'}
for l in open('node_modules/hanzi/lib/data/cedict_ts.u8.js',encoding='utf-8'):
  m=re.match(r'(\S+) \S+ \[([^\]]+)\] /',l)
  if not m: continue
  sy=m.group(2).split()
  for x in sy: SYL.add(re.sub(r'[1-5]$','',x.lower().replace('u:','v')))
  if len(sy)==len(m.group(1)) and not any(ch.isupper() for ch in m.group(2)[:1]):
    CED.setdefault(m.group(1),[]).append([num2mark(x) for x in sy])
  elif len(sy)==len(m.group(1)):
    CED.setdefault(m.group(1),[]).append([num2mark(x) for x in sy])
SYL={s for s in SYL if re.fullmatch(r'[a-z]+',s)}

def split_py(p,n):
  """Split a written pinyin string like "bùhǎoyìsi" into n syllables, or None."""
  p=re.sub(r'[()（）]','',p.strip())
  parts=[x for x in re.split(r"[\s'’\-]+",p) if x]
  def splits(part):
    pl=plain(part);res=[]
    def go(i,acc):
      if len(res)>8: return
      if i==len(pl): res.append(acc);return
      for j in range(min(len(pl),i+6),i,-1):
        if pl[i:j] in SYL: go(j,acc+[part[i:j]])
    go(0,[]);return res
  combos=[[]]
  for part in parts:
    ss=splits(part)
    if not ss: return None
    combos=[c+s for c in combos for s in ss][:64]
  for c in combos:
    if len(c)==n: return [x.lower() for x in c]
  return None

TW={}   # word -> list of syllables (Taiwan reading)
def add_tw(word,p):
  if len(word)<2 or not all(HAN.match(c) for c in word): return
  s=split_py(p,len(word))
  if s and word not in TW: TW[word]=s

def syl(text):
  chars=list(text)
  base=pinyin(text,style=Style.TONE,errors=lambda x:list(x))
  assert len(base)==len(chars),(text,len(base),len(chars))
  out=[[c,b[0],bool(HAN.match(c))] for c,b in zip(chars,base)]
  pos=0
  for tok in segm.seg(text):
    n=len(tok)
    if n>=2 and all(HAN.match(c) for c in tok):
      cur=[x[1] for x in out[pos:pos+n]]
      if tok in TW: new=TW[tok]
      elif tok in CED and plain(''.join(cur)) not in [plain(''.join(r)) for r in CED[tok]]: new=CED[tok][0]
      else: new=None
      if new and len(new)==n:
        for k in range(n): out[pos+k][1]=new[k]
    pos+=n
  for i,(c,p,cn) in enumerate(out):
    if c=='得' and not (i+1<len(out) and out[i+1][0]=='到') and (i==0 or out[i-1][2]) and p in ('dé','dě','děi') and not (i+1<len(out) and out[i+1][0] in '獎分了罪意'): out[i][1]='de'
  for i,(c,p,cn) in enumerate(out):
    nxt=out[i+1] if i+1<len(out) else None
    if c=='不' and nxt and nxt[2]: out[i][1]='bú' if tone(nxt[1])==4 else 'bù'
    if c=='一' and nxt and nxt[2]:
      prev=out[i-1][0] if i else ''
      if (prev and prev in '第十') or nxt[0] in '月號日': out[i][1]='yī';continue
      if nxt[0] in '〇零一二三四五六七八九': out[i][1]='yī';continue
      out[i][1]='yí' if tone(nxt[1])==4 else 'yì'
  return out

def render(parts):
  s=''
  for c,p,cn in parts:
    if cn: s+=(' ' if s and not s.endswith((' ','“','(')) else '')+p
    elif c in PUN: s+=PUN[c]
    elif c==' ': s+=' '
    else:
      if s and re.search(r'[a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü]$',s): s+=' '
      s+=c
  s=re.sub(r'\s+',' ',s).strip()
  s=re.sub(r'([,.?!:;”])(?=[^\s,.?!:;”)])',r'\1 ',s)
  return s
def py(text): return re.sub(r'([a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü])([A-Z0-9])',r'\1 \2',render(syl(text)))
def py_word(sent,word,wp):
  if word not in sent: return py(sent)
  a,b=sent.split(word,1)
  pa,pb=py(a),py(b)
  r=(pa+' ' if pa and not re.search(r'[“(]$',pa) else pa)+wp
  if pb: r+=('' if pb[0] in ',.?!:;)”' else ' ')+pb
  return r
