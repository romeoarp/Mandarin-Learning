import re,math,warnings
warnings.filterwarnings('ignore')
import jieba,opencc
jieba.setLogLevel(60)
cc=opencc.OpenCC('t2s')
D=set()
for l in open('node_modules/hanzi/lib/data/cedict_ts.u8.js',encoding='utf-8'):
  m=re.match(r'(\S+) \S+ \[',l)
  if m: D.add(m.group(1))
PN=['高雄','健保卡','移民署','小美','大明','小王','小林','師大','台北','台中','淡水','花蓮','墾丁','九份','士林','故宮','陽明山','日月潭','出門','以前','以後','比較','珍珠奶茶','牛肉麵','臭豆腐','蚵仔煎','滷肉飯','小籠包','鳳梨酥','麻婆豆腐','水果','阿迪','峇里島','鋼捲','鋼板','鋼材','爐號','天車','堆高機','品管','品保','試片','分厘卡','卡尺','捲尺','鋼胚','熱軋','冷軋','酸洗','鍍鋅','軋延','良率','客訴','簽核','監工','型鋼','廢鋼','碳鋼','鋼筋','鋼管','小明','安娜','小白','太陽餅','面試官','工作人員']
BAD={'美的','想開','比高','雄冷','會下','一到','天去','門前','前要','書要','我先','是因為','來看','好要','說會','會放','張床','你學','看越','支貴','連會','連狗','雨越','半才','店開','貴有','冷有','我放','署辦','帶健','保卡','考得','塞得','小美買','書我買','要點','都會','在下','要好','請安','他用','要說','吃油'}
VOC=set()
def init(vocab):
  VOC.update(vocab)
  for v in vocab: jieba.add_word(cc.convert(v),freq=200000)
  for v in PN: jieba.add_word(cc.convert(v),freq=300000)
def fq(w): return jieba.get_FREQ(cc.convert(w)) or 0
def ok(w): return len(w)==1 or w in VOC or w in PN or (w in D and w not in BAD)
def fix(tok):
  if ok(tok): return [tok]
  n=len(tok);best=[(0,[])]+[None]*n
  for j in range(1,n+1):
    for i in range(max(0,j-6),j):
      w=tok[i:j]
      if best[i] is None or not ok(w): continue
      sc=best[i][0]+math.log(fq(w)+2)-18
      if best[j] is None or sc>best[j][0]: best[j]=(sc,best[i][1]+[w])
  return best[n][1]
def seg(t):
  s=cc.convert(t)
  if len(s)!=len(t): return list(t)
  return [x for _,a,b in jieba.tokenize(s) for x in fix(t[a:b])]
