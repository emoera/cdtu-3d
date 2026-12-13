"""Optional Playwright smoke test for a served CDTU Pages build. Read-only."""
import argparse
from math import hypot
from urllib.parse import parse_qs, urljoin, urlsplit
from pathlib import Path

def check_comparisons(tab, site, capture):
    """Switch all studies and check the paired images at each camera angle."""
    def check_pair(label):
        tab.wait_for_function("""() => ['#before','#after'].every(selector => {
          const img = document.querySelector(selector);
          return img.complete && img.naturalWidth > 0;
        })""")
        assert tab.evaluate('document.documentElement.scrollWidth <= innerWidth'), label
        before = tab.locator('#before').bounding_box()
        after = tab.locator('#after').bounding_box()
        assert max(abs(before[k]-after[k]) for k in ('x','y','width','height')) < 1, label
        assert tab.locator('.frame img').evaluate_all("""imgs => imgs.every(img => {
          const rect = img.getBoundingClientRect();
          return Math.abs(rect.width * img.naturalHeight / img.naturalWidth - rect.height) < 1;
        })"""), label

    tab.goto(urljoin(site, 'compare/#court'))
    links = tab.locator('.samples a')
    keys = ['lake', 'glass', 'cogs', 'plaza', 'training', 'roof', 'gym', 'court', 'bench',
            'skylight', 'dorm', 'door', 'ribs', 'bays', 'hatch', 'forum', 'seats', 'meadow']
    jumps = dict(training=12, roof=7, gym=14, court=14, skylight=11, door=14, ribs=14, bays=8)
    details = dict(ribs='gym.md#rib-survey', bays='facades.md#lake-bays', hatch='fitout-sources.md#hatch-posts',
                   forum='forum.md#y66', seats='forum.md#y66', meadow='realism.md#meadow')
    assert links.count() == len(keys)
    assert tab.locator('.samples [aria-current]').get_attribute('href') == '#court'
    for key in keys[7:] + keys[:7]:
        tab.locator(f'.samples a[href="#{key}"]').click()
        tab.locator(f'.samples a[href="#{key}"][aria-current]').wait_for()
        check_pair(key)
        assert tab.locator('#station').inner_text().startswith(f'{keys.index(key)+1:02d} / {len(keys):02d}')
        assert tab.locator('#angles').is_visible() == (key == 'dorm')
        jump = tab.locator('#jump')
        assert jump.is_visible() == (key in jumps)
        if key in jumps:
            assert jump.get_attribute('href') == '../web/?view=' + str(jumps[key])
        else:
            assert jump.get_attribute('href') is None
        slider = tab.locator('input[type=range]')
        assert slider.input_value() == '45'
        expected = {'court': '两场复核', 'dorm': '二次试拍'}.get(key, '修订后')
        assert expected in slider.get_attribute('aria-valuetext')
        if key in ('gym','court','bench','skylight','dorm','door') or key in details:
            capture('compare-' + key)
        if key in details:
            assert details[key] in tab.locator('#method').get_attribute('href')
            for side in ('before', 'after'):
                assert tab.locator('#'+side).get_attribute('src') == f'{key}-{side}.webp'
            slider.scroll_into_view_if_needed()
            rect = slider.bounding_box()
            y = rect['y'] + rect['height'] / 2
            tab.mouse.move(rect['x'] + rect['width'] * .45, y)
            tab.mouse.down()
            tab.mouse.move(rect['x'] + rect['width'] * .8, y, steps=5)
            tab.mouse.up()
            cut = int(slider.input_value())
            assert 75 <= cut <= 85, (key, cut)
            assert tab.locator('.frame').evaluate("e=>e.style.getPropertyValue('--cut')") == f'{cut}%'
        if key == 'dorm':
            for angle in ('aisle', 'desk', 'wash'):
                if angle != 'aisle':
                    tab.locator(f'#angles [value="{angle}"]').click()
                assert tab.locator('#angles [aria-pressed="true"]').get_attribute('value') == angle
                check_pair(angle)
                for side in ('before', 'after'):
                    assert tab.locator('#'+side).get_attribute('src') == f'dorm-{angle}-{side}.webp'
        for cut in ('100','0'):
            tab.locator(f'button[data-show="{cut}"]').click()
            assert slider.input_value() == cut
        slider.press('ArrowRight')
        assert slider.input_value() == '1'


def main():
    from playwright.sync_api import sync_playwright, expect
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',help='Site root including the trailing slash')
    p.add_argument('--browser',help='Optional chromium executable')
    p.add_argument('--touch',action='store_true')
    p.add_argument('--swiftshader',action='store_true',help='Use the Chromium software WebGL backend in CI')
    p.add_argument('--captures',type=Path)
    a=p.parse_args()
    if not a.site.endswith('/') or urlsplit(a.site).scheme not in ('http','https'):
        p.error('Supply the full http(s) address and trailing slash')
    if a.captures:
        a.captures.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        flags=['--enable-unsafe-swiftshader','--use-angle=swiftshader','--ignore-gpu-blocklist'] if a.swiftshader else []
        browser=pw.chromium.launch(executable_path=a.browser,headless=True,args=flags)
        size={'width':390,'height':754} if a.touch else {'width':1280,'height':800}
        ctx=browser.new_context(viewport=size,has_touch=a.touch,is_mobile=a.touch)
        ctx.grant_permissions(['clipboard-write','clipboard-read'])
        tab=ctx.new_page()
        tab.set_default_timeout(480000 if a.swiftshader else 180000)
        errors=[]
        tab.on('pageerror',lambda e:errors.append(str(e)))
        tab.on('response',lambda r:errors.append(str(r.status)+' '+r.url) if r.status>=400 else None)
        tab.on('console',lambda m:errors.append(m.text[:200]) if m.type=='error' else None)
        def capture(label):
            if a.captures:tab.screenshot(path=a.captures/(label+'.jpg'))
        tab.goto(a.site)
        tab.locator('.shot').first.wait_for()
        for i in range(1,9):
            tab.keyboard.press(str(i))
            tab.wait_for_function("document.querySelector('#photo').complete && document.querySelector('#photo').naturalWidth>0")
            assert tab.locator('#enter').get_attribute('href')=='web/?view='+str(i)
        tab.keyboard.press('4')
        if tab.locator('.dusk').is_visible():
            tab.locator('.dusk').click()
            tab.wait_for_function("document.querySelector('#photo').complete && document.querySelector('#photo').naturalWidth>0")
            assert 'light=dusk' in tab.url
            tab.locator('.dusk').click()
        if tab.locator('.film').is_visible():
            tab.locator('.film').click()
            tab.wait_for_function("document.querySelector('video').readyState>=2")
            assert abs(tab.locator('video').evaluate('v=>v.duration')-60)<.05
            tab.locator('dialog .close').click()
        capture('gallery')
        tab.locator('#enter').click()
        # The unprocessed development HTML looks similar but requests the
        # uncompressed model and a crest outside the deployed Pages subtree.
        assert tab.locator('html').get_attribute('data-pages') == 'yibin'
        assert tab.locator('.title img').get_attribute('src') == './mark.svg'
        assert 'cdn.jsdelivr.net' not in tab.locator('script[type=importmap]').inner_text()
        tab.locator('#view').wait_for()
        resources=tab.evaluate("() => performance.getEntriesByType('resource').map(e=>e.name)")
        def revision(path):
            match=[urlsplit(url) for url in resources if urlsplit(url).path.endswith(path)]
            assert match,path
            key=parse_qs(match[-1].query).get('v',[''])[0]
            assert len(key)==16 and all(c in '0123456789abcdef' for c in key),(path,key)
            return key
        assert revision('/web/viewer.js')==revision('/outputs/yibin/CDTU-Yibin.glb.gz')
        assert tab.locator('#view option').count()==14
        assert tab.locator('#view').input_value()=='3'
        print(tab.locator('#stats').text_content(),flush=True)
        capture('square')
        tab.mouse.move(185,344)
        tab.mouse.down()
        tab.mouse.move(203,314)
        tab.mouse.up()
        tab.locator('#share').click()
        original=tab.url
        assert '#p=w,' in original
        assert tab.evaluate("() => navigator.clipboard.readText()") == original
        tab.reload()
        tab.locator('#view').wait_for()
        tab.locator('#share').click()
        assert tab.url==original,(tab.url,original)
        for view, name, gallery in [('9','田径场',8), ('10','图书馆中庭',5), ('11','西南实训楼',1)]:
            tab.locator('#view').select_option(view)
            assert tab.locator('#view option:checked').inner_text()==name
            assert tab.locator('#atlas').get_attribute('href')=='../?view='+str(gallery)
            if name=='图书馆中庭':
                assert tab.locator('#guard').get_attribute('aria-pressed')=='true'
        capture('training')
        tab.locator('#view').select_option('12')
        assert tab.locator('#view option:checked').inner_text()=='大礼堂'
        assert tab.locator('#atlas').get_attribute('href')=='../?view=7'
        assert tab.locator('#guard').get_attribute('aria-pressed')=='true'
        expect(tab.locator('#altitude')).to_have_text('标高 6.3 m',timeout=90000)
        capture('theatre')
        # The centre of the aisle is straight ahead. One wheel tick descends
        # several half-steps without passing through a seat or leaving the hall.
        tab.locator('#campus').dispatch_event('wheel',{'deltaY':-120})
        expect(tab.locator('#altitude')).to_have_text('标高 5.7 m',timeout=90000)
        assert not tab.locator('#status').text_content()
        tab.locator('#share').click()
        view=tab.url
        assert '?view=13#p=w,' in view
        tab.reload()
        tab.locator('#view').wait_for()
        assert tab.locator('#view').input_value()=='12'
        assert tab.locator('#atlas').get_attribute('href')=='../?view=7'
        tab.locator('#share').click()
        assert tab.url==view,(tab.url,view)
        tab.locator('#view').select_option('13')
        assert tab.locator('#view option:checked').inner_text()=='体育馆'
        assert tab.locator('#atlas').get_attribute('href')=='../?view=1'
        assert tab.locator('#guard').get_attribute('aria-pressed')=='true'
        expect(tab.locator('#altitude')).to_have_text('标高 6.8 m',timeout=90000)
        capture('gym')
        # The court is flat, so compare shared positions to check movement.
        tab.locator('#share').click()
        x,y,z=map(float,tab.url.split('#p=w,')[1].split(',')[:3])
        tab.locator('#campus').dispatch_event('wheel',{'deltaY':-120})
        assert not tab.locator('#status').text_content()
        tab.locator('#share').click()
        view=tab.url
        assert '?view=14#p=w,' in view
        u,h,v=map(float,view.split('#p=w,')[1].split(',')[:3])
        assert abs(hypot(u-x,v-z)-1.68)<.002 and h==y
        tab.reload()
        tab.locator('#view').wait_for()
        assert tab.locator('#view').input_value()=='13'
        assert tab.locator('#atlas').get_attribute('href')=='../?view=1'
        tab.locator('#share').click()
        assert tab.url==view,(tab.url,view)
        tab.locator('#view').select_option('8')
        assert tab.locator('#atlas').get_attribute('href')=='../?view=6'
        tab.locator('#atlas').click()
        tab.locator('.shot').first.wait_for()
        assert tab.url.endswith('?view=6')
        tab.goto(urljoin(a.site,'atlas.html'))
        tab.locator('svg').first.wait_for(state='attached')
        capture('atlas')
        check_comparisons(tab, a.site, capture)
        browser.close()
        if errors:raise RuntimeError(errors)
        print('PASS',a.site,size)
if __name__=='__main__':main()
