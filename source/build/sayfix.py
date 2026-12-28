"""TTS pronunciation helper: for polyphonic characters (多音字), the phone's TTS engine
sometimes picks the wrong reading when a word is spoken on its own (e.g. 房間).
We replace such characters with a common homophone that has only one reading,
so the audio matches the Taiwan pinyin shown in the app. Text on screen is unchanged."""
import re
from pypinyin import pinyin,Style
from wordfreq import zipf_frequency as zf
POLY=set('間行長重得還覺樂數調便好為量降將相傳種背處差朝乾薄空散少分盛正中和興發都地著給教假角結解卷看累落露磨難寧片強曲任塞似省屬宿提削血應與載轉作只參曾藏稱乘創大擔當倒斗度縫更供冠號橫華劃會系夾校盡勁據卡殼率綠抹模迫撲鋪奇切親圈舍識說踏通旋壓要葉遺晃扎佔折鑽禁濟漂仇單沈背扁蔓剝把爸埋夫哄喝嚇奔泊秘畜澄蹊扇彈頭得冷差刨咽暴辟兒否吭佛伯擂炮鮮騎思燕瀑脯頸柏迷石戲撒沒丁')
TONE={'ā':('a',1),'á':('a',2),'ǎ':('a',3),'à':('a',4),'ē':('e',1),'é':('e',2),'ě':('e',3),'è':('e',4),'ī':('i',1),'í':('i',2),'ǐ':('i',3),'ì':('i',4),'ō':('o',1),'ó':('o',2),'ǒ':('o',3),'ò':('o',4),'ū':('u',1),'ú':('u',2),'ǔ':('u',3),'ù':('u',4),'ǖ':('ü',1),'ǘ':('ü',2),'ǚ':('ü',3),'ǜ':('ü',4)}
def tone(s):
  for ch in s:
    if ch in TONE: return TONE[ch][1]
  return 0
_RD=None
def _load():
  global _RD
  from pyengine import num2mark
  _RD={}
  for l in open('node_modules/hanzi/lib/data/cedict_ts.u8.js',encoding='utf-8'):
    m=re.match(r'(\S) \S \[([^\]]+)\] /(.*)/',l)
    if not m: continue
    c,py,df=m.groups()
    if py[:1].isupper(): continue
    ds=[d for d in df.split('/') if d and not re.match(r'(old |archaic |)(variant of|surname|used in|see )',d)]
    if not ds: continue
    _RD.setdefault(c,set()).add(num2mark(py.lower()))
def readings(c):
  """common readings of a single character (CC-CEDICT, names/variants ignored)"""
  if _RD is None: _load()
  r=_RD.get(c)
  if r: return sorted(r)
  try: return sorted(set(pinyin(c,heteronym=True,style=Style.TONE)[0]))
  except Exception: return []
AUTO=set()
def build_subs(chars):
  """syllable(with tone mark) -> most common unambiguous traditional char"""
  best={}
  for c in chars:
    if len([x for x in readings(c) if tone(x)])>1: AUTO.add(c)
  for c in chars:
    if c in POLY or c in AUTO or c in '一不': continue
    r=readings(c)
    if len(r)!=1: continue
    s=r[0]
    if not tone(s): continue
    f=zf(c,'zh')
    if f<3.0: continue
    if s not in best or f>best[s][1]: best[s]=(c,f)
  return {s:c for s,(c,f) in best.items()}
def fix(word,syls,SUB):
  """word: hanzi, syls: list of tone-marked syllables (Taiwan). returns spoken text or None"""
  if not syls or len(syls)!=len(word): return None
  out=[];chg=False
  for c,s in zip(word,syls):
    s=s.lower().strip()
    if (c in POLY or c in AUTO) and tone(s) and s in SUB and SUB[s]!=c:
      out.append(SUB[s]);chg=True
    else: out.append(c)
  return ''.join(out) if chg else None
