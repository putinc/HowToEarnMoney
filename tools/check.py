"""Recompute selected book examples and generate a traceable source index."""
from pathlib import Path
import re, math
from urllib.parse import urlsplit, unquote
ROOT = Path(__file__).resolve().parents[1]
parts = sorted(p for d in ('book','library','guide') for p in (ROOT/d).glob('[0-9][0-9].md'))
seen = {}
for path in parts:
    body = path.read_text(encoding='utf-8')
    assert body.startswith('# '), path
    for label, link in re.findall(r'\[([^\]]+)\]\(([^)]+)\)',body):
        if urlsplit(link).scheme in ('http','https'):
            seen.setdefault(link,{}).setdefault(path.relative_to(ROOT).as_posix(),label)
        else:
            assert (path.parent / unquote(urlsplit(link).path)).is_file(), (path,link)
out=['# 原文与数据索引','','按首次出现位置列出。相同网址合并，论文的不同版本、不同页面和同一研究的追踪可能各占一行。来源类型与边界见对应章节。','','|编号|原文或定位|出现位置|','|---|---|---|']
for i,(url, refs) in enumerate(seen.items(),1):
    label=next(iter(refs.values())).replace('|','／')
    out.append(f'|{i:02}|[{label}]({url})|'+ ' · '.join(f'[{k[:-3]}]({k})' for k in refs)+'|')
(ROOT/'SOURCES.md').write_text('\n'.join(out)+'\n',encoding='utf-8')
def peak(flows):
    return max([0]+[-sum(flows[:i]) for i in range(1,len(flows)+1)])
assert peak([-800,-500,1800])==1300
assert peak([600,-800,-500,-700,1200])==1400
assert (math.ceil(500/9),math.ceil(700/9),math.ceil(900/11))==(56,78,82)
assert [9*q-700 for q in (50,70,80,90)]==[-250,-70,20,110]
assert abs((1/10.1)/(.5/8.2)-1.624)<.001
assert [round(x/23769*100,2) for x in (2551,21218,12512,4294,6488,8706,7130)]==[10.73,89.27,52.64,18.07,27.30,36.63,30.00]
assert round((32894706/35269083-1)*100,2)==-6.73
assert 99*80-45*100-800-200-2000-320==100
assert math.ceil(18000/624*100)==2885
assert math.ceil((600+35*10)/(300-80-4*35))==12
assert (40-10)//4==7
assert math.ceil(3300/(300-80))==15
assert 10*(300-80)-3300==-1100
assert math.isclose((7200-1000)/250,24.8)
assert math.isclose((150-25)/6,20.8333333333)
assert math.isclose((100-15-20)/3,21.6666666667)
assert (1000*.48-120)/16==22.5
assert (750-375-70-1600/20)/10==22.5
assert (70*(12-1)+30*2-100-200)/100==5.3
assert (70*(12-1)-100-200)/100==4.7
for number,start,end in ((11,1,13),(12,13,21)):
    cards=(ROOT/f'guide/{number}.md').read_text(encoding='utf-8')
    assert re.findall(r'^## (E[0-9]{3})$',cards,re.M)==[f'E{i:03}' for i in range(start,end)]
    for card in re.split(r'^## E[0-9]{3}$',cards,flags=re.M)[1:]:
        assert all(x in card for x in ('**适合**','**投入**','**具体操作','**可验收结果**','https://')), card[:80]
assert (3000//60,6000//60,150//2)==(50,100,75)
assert 3000*10-6000==24000 and 600000*.04==24000
assert round((1-1/1.03)*100,2)==2.91
assert (240//3,(240+150)//3)==(80,130)
assert (680//17,(680+340)//17,10*2*2.5)==(40,60,50)
assert 4000*.25-900-120==-20
assert (2*40-20)/3==20
assert (480//40)*(30-5)-200==100
assert 1000-700-200+100-20==180
assert (5*200-200-400)/10==40
assert 18000-15000-4000==-1000
print(len(parts),'readings,',len(seen),'unique URLs. Selected arithmetic checks passed.')
