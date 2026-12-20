from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
 b=p.chromium.launch(channel="chrome",args=['--no-sandbox'])
 for w in [1280,390]:
  t=b.new_page(viewport={'width':w,'height':940});t.on('pageerror',lambda e:print(e));t.goto(Path('_site/index.html').resolve().as_uri());t.wait_for_timeout(300)
  t.screenshot(path=f'/tmp/page{w}.png');assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
  t.get_by_text('Earring',exact=True).first.click();t.locator('#patch').click();t.wait_for_timeout(200);t.locator('#play').click();t.locator('#frame').fill('8');assert t.locator('#counter').inner_text()=='9 / 16';t.locator('#filter').select_option('Eyes');t.locator('#next').click();assert t.locator('#page').inner_text()=='7–12 of 42';t.locator('#category').select_option('Type');assert t.locator('#frequency .row').count()==7
