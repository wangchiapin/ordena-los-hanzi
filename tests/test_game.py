"""漢字收納的自動測試：四種螢幕、兩種玩法、三個難度、繁簡、唸不唸、點選與拖曳、放錯、滿格結束。
執行：python3 tests/test_game.py（要先裝 playwright 和 chromium）。最後印出 PASS 才算通過。"""
import re
from playwright.sync_api import sync_playwright
import os,sys
H=sys.argv[1] if len(sys.argv)>1 else os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','index.html')
H=os.path.abspath(H)
import unicodedata,collections
src=open(H).read();G={};TO={};N=collections.Counter()
for g,l in re.findall(r"^ (\w+):'(.*?)'",re.search(r"const RAW=\{(.*?)\};",src,re.S).group(1),re.M):
    for w in l.split(' '):
        m=re.match(r'(.)(.)([^:]+):(.+)$',w);q=unicodedata.normalize('NFD',m[3]);v=[i+1 for i,c in enumerate('\u0304\u0301\u030c\u0300') if c in q];assert len(v)==1,w
        N[m[1]]+=1
        for c in m[1],m[2]:TO[c]=v[0];G[c]=g
print('dup',[c for c in N if N[c]>1],'total',len(N),collections.Counter(TO[c] for c in N))
T={};SEEN=set()
POS="[...document.querySelectorAll('#items .it')].map(e=>[e.dataset.id,e.style.transform])"
with sync_playwright() as p:
    b=p.chromium.launch()
    for vw,vh in((390,760),(360,600),(430,850),(900,760)):
        g=b.new_page(viewport={'width':vw,'height':vh},has_touch=True);errs=[]
        g.on('pageerror',lambda e:errs.append(str(e)));g.goto('file://'+H)
        for lv in(0,1,2):
            for si,mode in((('false','tone'),('true','tone'),('false','cat'),('true','cat2')) if vw==390 else(('false','tone'),('false','cat'))):
                if not(lv==0 and si=='false' and mode=='tone'):g.click('[data-a=menu]')
                g.click(f'[data-k=lv][data-v="{lv}"]');g.click(f'[data-k=si][data-v={si}]');g.click(f'[data-k=say][data-v={"true" if lv else "false"}]')
                g.click('[data-k=mode][data-v*="%s"]'%mode[:3].replace('ton','tone'))
                if mode[:3]=='cat':
                    assert g.locator('[data-c]').count()==0
                g.click('[data-a=new]')
                if mode=='tone':T=dict(TO)
                else:
                    L={'动物':'animal','動物':'animal','食物':'food','颜色':'color','顏色':'color','昆虫':'insect','昆蟲':'insect','身体':'body','身體':'body','大自然':'nature','物品':'thing'}
                    o=[L[x] for x in g.locator('.box .cat').all_inner_texts()];T={c:o.index(G[c])+1 for c in G if G[c] in o}
                n=g.locator('#items .it').count();nb=g.locator('.box').count();SEEN.add((nb,lv));assert nb in((4,) if mode=='tone' else (3,4));assert n==([15,24,27] if nb==3 else [16,24,32])[lv],(n,nb)
                g.wait_for_timeout(2500);a=dict(g.evaluate(POS));g.wait_for_timeout(500);c=dict(g.evaluate(POS))
                moving=sum(a[i]!=c[i] for i in a)
                ang=[abs(float(re.search(r'rotate\((.*?)rad',v).group(1))) for v in c.values()]
                out=g.evaluate("[...document.querySelectorAll('#items .it')].filter(e=>{const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;return x<0||x>innerWidth||y>innerHeight||y<200}).length")
                
                print(vw,lv,si,mode,'moving',moving,'out',out,'tilt>50deg',sum(x>.87 for x in ang))
                # tap by touch at a real screen point
                r=g.evaluate("()=>{const r=[...document.querySelectorAll('#items .it')].sort((a,b)=>b.style.zIndex-a.style.zIndex)[0].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
                g.touchscreen.tap(*r);w=g.inner_text('#hold strong');t=T[w];x=t%nb+1
                g.click(f'#b{x}');assert g.locator('.slot button').count()==1
                g.click('.slot button');g.click(f'#b{x}');assert g.locator('#hold.bad em').count()==1
                g.click(f'#b{t}');assert g.locator('.slot button').count()==0
                # take low ones: do others fall?
                before=dict(g.evaluate(POS));fell=0
                for _ in range(4):
                    e=g.evaluate("()=>{const l=[...document.querySelectorAll('#items .it')].map(e=>[e.getBoundingClientRect().bottom,e]).sort((a,b)=>b[0]-a[0])[2][1];l.click();return l.ariaLabel}");g.click(f'#b{T[e]}')
                g.wait_for_timeout(1500);af=dict(g.evaluate(POS));fell=sum(af[i]!=before[i] for i in af)
                # drag & let go mid-air, then drag into box
                for box in(False,True):
                    r=g.evaluate("()=>{const r=[...document.querySelectorAll('#items .it')].sort((a,b)=>b.style.zIndex-a.style.zIndex)[0].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
                    m=g.locator('#items .it').count();g.mouse.move(*r);g.mouse.down();g.mouse.move(r[0]+15,r[1]-15);w=g.inner_text('#hold strong')
                    if box:
                        q=g.locator(f'#b{T[w]}').bounding_box();g.mouse.move(q['x']+30,q['y']+50,steps=4)
                    else:
                        g.mouse.move(vw/2,vh*.62,steps=4)
                    g.mouse.up();assert g.locator('#items .it').count()==m-(1 if box else 0)
                    g.wait_for_timeout(900)
                print('   others moved after taking 4:',fell)
                while g.locator('#items .it').count():
                    e=g.locator('#items .it').first;t=T[e.get_attribute('aria-label')];e.evaluate('e=>e.click()');g.click(f'#b{t}')
                g.wait_for_selector('#rev');assert '收好了' in g.inner_text('#card')
        g.click('[data-a=new]')
        o=[L[x] for x in g.locator('.box .cat').all_inner_texts()];T={c:o.index(G[c])+1 for c in G if G[c] in o}
        for i in range(5):
            e=g.locator('#items .it').first;t=T[e.get_attribute('aria-label')];e.evaluate('e=>e.click()');g.click(f'#b{t%g.locator('.box').count()+1}')
        g.wait_for_selector('#rev');assert '放滿' in g.inner_text('#card')
        print(vw,'errors',errs);assert not errs
    b.close()
print('box counts seen',sorted(SEEN))
print('PASS')
