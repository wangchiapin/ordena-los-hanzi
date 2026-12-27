"""漢字收納的自動測試。執行：python3 tests/test_game.py（要先裝 playwright 和 chromium）。最後印出 PASS 才算通過。
測：四種螢幕、兩種玩法、三個難度、繁簡、唸不唸、點選與拖曳、放錯、滿格結束、
    共用設定（字形、語言、拼音注音、語速）每個值、分享的一句話、遊玩紀錄（假的 Firebase，不連網）。"""
import collections, json, os, re, sys, unicodedata
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
ARG = [a for a in sys.argv[1:] if not a.startswith('--')]
H = os.path.abspath(ARG[0] if ARG else os.path.join(HERE, '..', 'index.html'))
QUICK = '--quick' in sys.argv
src = open(H, encoding='utf8').read()
G, TO, INFO, N = {}, {}, {}, collections.Counter()
for g, l in re.findall(r"^ (\w+):'(.*?)'", re.search(r"const RAW=\{(.*?)\n\};", src, re.S).group(1), re.M):
    for w in l.split(' '):
        m = re.match(r'(.)(.)([^:]+):([^:]+):(.+)$', w); q = unicodedata.normalize('NFD', m[3])
        t = [i+1 for i, c in enumerate('\u0304\u0301\u030c\u0300') if c in q]; assert len(t) == 1, w
        N[m[1]] += 1
        for c in (m[1], m[2]): TO[c] = t[0]; G[c] = g; INFO[c] = m
assert len(N) == 107 and max(N.values()) == 1
CAT = {'动物':'animal','動物':'animal','食物':'food','颜色':'color','顏色':'color','昆虫':'insect','昆蟲':'insect','身体':'body','身體':'body','大自然':'nature','物品':'thing'}
APP = "export function initializeApp(c,n){return {c,n}}"
AUTH = "const a={currentUser:null,authStateReady:async()=>{}};export const getAuth=()=>a;export const signInAnonymously=async()=>{a.currentUser={uid:'U1'}};"
FS = """const op=(k,p,d)=>(window.__ops=window.__ops||[]).push({k,p,d});
export const getFirestore=a=>({a}),collection=(d,...p)=>({path:p.join('/')}),doc=(d,...p)=>({path:p.join('/')}),serverTimestamp=()=>'TS';
export async function setDoc(r,d){op('set',r.path,d)}
export async function addDoc(c,d){op('add',c.path,d);return {id:'P'+window.__ops.length}}
export async function updateDoc(r,d){op('update',r.path,d)}"""
INIT = """window.__say=[];window.__share=[];
Object.defineProperty(window,'speechSynthesis',{value:{cancel(){},getVoices:()=>[{lang:'zh-HK',name:'x'},{lang:'zh-TW',name:'tw'}],speak(u){__say.push([u.text,u.rate,u.voice&&u.voice.lang])},addEventListener(){}}});
window.SpeechSynthesisUtterance=function(t){this.text=t};
navigator.share=async d=>{__share.push(d)};"""
def route(r):
    u = r.request.url
    if u.startswith('file:'): return r.continue_()
    if 'firebasejs' in u:
        return r.fulfill(status=200, content_type='application/javascript', headers={'Access-Control-Allow-Origin':'*'}, body=APP if 'firebase-app' in u else FS if 'firestore' in u else AUTH)
    r.abort()
POS = "[...document.querySelectorAll('#items .it')].map(e=>[e.dataset.id,e.style.transform])"
TOP = "()=>{const r=[...document.querySelectorAll('#items .it')].sort((a,b)=>b.style.zIndex-a.style.zIndex)[0].getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}"
SEEN = set()
def page(b, vw, vh, settings=None):
    c = b.new_context(viewport={'width':vw,'height':vh}, has_touch=True); g = c.new_page(); g.errs = []
    g.on('pageerror', lambda e: g.errs.append(str(e))); g.route('**/*', route); g.add_init_script(INIT)
    if settings: g.add_init_script("if(!localStorage.getItem('hanziGames.settings'))localStorage.setItem('hanziGames.settings',%s)" % json.dumps(json.dumps(settings)))
    g.goto('file://'+H); return g
def answers(g, mode):
    if mode == 'tone': return dict(TO)
    o = [CAT[x] for x in g.locator('.box .cat').all_inner_texts()]
    return {c: o.index(G[c])+1 for c in G if G[c] in o}
def new(g, mode, lv, say=True):
    g.click(f'[data-k=mode][data-v*="{mode}"]'); g.click(f'[data-k=lv][data-v="{lv}"]'); g.click(f'[data-k=say][data-v="{str(say).lower()}"]')
    g.click('[data-a=new]'); return answers(g, mode)
def clear(g, T):
    while g.locator('#items .it').count():
        e = g.locator('#items .it').first; t = T[e.get_attribute('aria-label')]; e.evaluate('e=>e.click()'); g.click(f'#b{t}')
    g.wait_for_selector('#rev',state='attached')
def wrong(g, T):
    e = g.locator('#items .it').first; c = e.get_attribute('aria-label'); e.evaluate('e=>e.click()'); g.click(f"#b{T[c]%g.locator('.box').count()+1}"); return c
with sync_playwright() as p:
    b = p.chromium.launch()
    # 1 玩法 × 難度 × 螢幕
    for vw, vh in ((390,760),(360,600),(430,850),(900,760))[:1 if QUICK else 4]:
        g = page(b, vw, vh)
        for lv in (0,1,2):
            for mode in ('tone','cat'):
                T = new(g, mode, lv, bool(lv)); nb = g.locator('.box').count(); n = g.locator('#items .it').count()
                SEEN.add((nb,lv)); assert nb in ((4,) if mode == 'tone' else (3,4))
                assert n == ([15,24,27] if nb == 3 else [16,24,32])[lv], (n, nb)
                g.wait_for_timeout(2200)
                out = g.evaluate("()=>{const q=document.getElementById('scene').getBoundingClientRect();return [...document.querySelectorAll('#items .it')].filter(e=>{const r=e.getBoundingClientRect(),x=r.x+r.width/2,y=r.y+r.height/2;return x<q.left||x>q.right||y<q.top||y>q.bottom}).length}")
                assert out == 0, '有字跑出畫面'
                assert not g.evaluate('document.documentElement.scrollWidth>innerWidth||document.documentElement.scrollHeight>innerHeight+1')
                k0 = g.evaluate('__say.length'); g.touchscreen.tap(*g.evaluate(TOP)); w = g.inner_text('#hold strong'); t = T[w]; x = t%nb+1
                assert (g.evaluate('__say.length') > k0) == bool(lv), '拿起來就唸'
                g.click(f'#b{x}'); assert g.locator('.slot button').count() == 1
                g.click('.slot button'); g.click(f'#b{x}'); assert g.locator('#hold.bad em').count() == 1
                g.click(f'#b{t}'); assert g.locator('.slot button').count() == 0
                for box in (False, True):
                    r = g.evaluate(TOP); m = g.locator('#items .it').count(); g.mouse.move(*r); g.mouse.down(); g.mouse.move(r[0]+15, r[1]-15); w = g.inner_text('#hold strong')
                    if box: q = g.locator(f'#b{T[w]}').bounding_box(); g.mouse.move(q['x']+30, q['y']+50, steps=4)
                    else: g.mouse.move(vw/2, vh*.62, steps=4)
                    g.mouse.up(); assert g.locator('#items .it').count() == m-(1 if box else 0); g.wait_for_timeout(700)
                clear(g, T); assert '收好了' in g.inner_text('#card'); g.click('[data-a=menu]')
        T = new(g, 'cat', 0)
        for i in range(5): wrong(g, T)
        g.wait_for_selector('#rev',state='attached'); assert '放滿' in g.inner_text('#card') and g.locator('#rev button').count() == 5
        assert not g.errs, g.errs; print(vw, 'ok')
    # 2 共用設定：每個值都用真的按鈕按一次
    g = page(b, 390, 760); fixed = lambda: g.inner_text('#app') + g.inner_text('#card')
    def setv(k, v): g.click('#menu') if g.locator('#veil').is_hidden() else None; g.click('[data-a=set]'); g.click(f"[data-s={k}][data-v*={v}]"); assert json.loads(g.evaluate("localStorage.getItem('hanziGames.settings')"))[k] == v; g.click('[data-a=menu]')
    for lang, has, hasnt in (('es',['Empezar'],['Start']),('en',['Start'],['Empezar']),('zh',['開始'],['Empezar','Start'])):
        setv('lang', lang); m = g.inner_text('#card')
        assert all(x in m for x in has) and not any(x in m for x in hasnt), (lang, m)
        T = new(g, 'cat', 0); c = wrong(g, T); g.click('.slot button'); txt = g.inner_text('#hold'); I = INFO[c]
        mean = {'es': I[4], 'en': I[5], 'zh': None}[lang]
        if mean: assert mean.replace('_',' ') in txt, txt
        if lang == 'zh':
            body = re.sub(r'@\w+|Ordena los hanzi', '', g.evaluate("document.getElementById('app').innerText")); left = re.sub('[^A-Za-z]', '', unicodedata.normalize('NFD', body.replace(I[3], '')))
            assert left == '', left
    setv('lang', 'es')
    for ph in ('pinyin','zhuyin','both','off'):
        setv('phon', ph)
        for mode in ('tone','cat'):
            T = new(g, mode, 0); e = g.locator('#items .it').first; c = e.get_attribute('aria-label'); e.evaluate('e=>e.click()')
            em = g.locator('#hold em'); got = em.inner_text() if em.count() else ''; I = INFO[c]
            zy = json.loads(re.search(r"const ZY=(\{.*?\});", src)[1].replace("'", '"'))[I[3]]; py = I[3]
            if mode == 'tone': py = unicodedata.normalize('NFC', re.sub('[\u0300\u0301\u0304\u030c]', '', unicodedata.normalize('NFD', py))); zy = re.sub('[ˊˇˋ]', '', zy)
            assert got == {'pinyin':py,'zhuyin':zy,'both':py+' '+zy,'off':''}[ph], (ph, mode, got); g.click('#menu')
    setv('phon', 'pinyin')
    for rate, v in (('slow',.45),('normal',.65),('fast',.85)):
        setv('rate', rate); new(g, 'tone', 0); g.locator('#items .it').first.evaluate('e=>e.click()'); assert g.evaluate('__say.at(-1)')[1:] == [v, 'zh-TW']; g.click('#menu')
    setv('script', 'simp'); trad = set('聲調選單類顏動蟲體難設繁')  # 簡體介面不該出現的繁體字
    for a in ('menu','set'):
        if a == 'set': g.click('[data-a=set]')
        bad = trad & set(g.inner_text('#card').replace('繁体','')); assert not bad, bad
    g.click('[data-a=menu]'); T = new(g, 'cat', 1); assert not trad & set(g.inner_text('#boxes'))
    g.reload(); assert g.inner_text('#top h1') == '汉字收纳', '重新整理後設定要留著'
    print('設定 ok')
    # 3 分享
    for lang in ('es','en','zh'):
        for mode in ('tone','cat'):
            for case in ('perfect','miss','lose'):
                g = page(b, 390, 760, {'v':1,'script':'trad','lang':lang,'phon':'pinyin','rate':'normal'}); T = new(g, mode, 0); c = None
                if case == 'lose': c = wrong(g, T); [wrong(g, T) for _ in range(4)]; g.wait_for_selector('#rev',state='attached')
                else:
                    if case == 'miss': c = wrong(g, T); g.click('.slot button'); g.click(f'#b{T[c]}')
                    clear(g, T)
                order = g.locator('#card [data-a]').evaluate_all('l=>l.map(e=>e.dataset.a)'); assert order.index('new') < order.index('share') < order.index('menu')
                g.click('[data-a=share]'); d = g.evaluate('__share.at(-1)')
                assert d['url'] == 'https://wangchiapin.github.io/ordena-los-hanzi/?ref=share'
                if c and case == 'miss': assert c in d['text']
                assert {'es':'¿Sabes','en':'Do you know','zh':'考考你'}[lang] in d['text']
                if vw and '--show' in sys.argv: print(lang, mode, case, '|', d['text'])
                assert not g.errs, g.errs; g.context.close()
    print('分享 ok')
    # 4 遊玩紀錄
    g = page(b, 390, 760); g.wait_for_timeout(3200); ops = lambda k: [o for o in g.evaluate('window.__ops||[]') if o['k'] == k]
    assert len(ops('set')) == 1 and ops('set')[0]['d']['game'] == 'ordena_hanzi'
    T = new(g, 'cat', 0, False); g.wait_for_timeout(300); a = ops('add'); assert len(a) == 1 and a[0]['p'] == 'plays' and a[0]['d']['level'] == 'cat_easy_nosay' and a[0]['d']['done'] is False
    assert len(ops('update')) == 0; clear(g, T); g.wait_for_timeout(300); u = ops('update'); assert len(u) == 1 and u[0]['d']['done'] is True and 'score' not in u[0]['d'] and u[0]['d']['secs'] >= 0
    print('遊玩紀錄 ok'); b.close()
assert QUICK or {x[0] for x in SEEN} == {3,4}
print('PASS')
