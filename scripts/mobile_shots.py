from playwright.sync_api import sync_playwright
import pathlib

ROOT = pathlib.Path('.').resolve()
url = f'file:///{ROOT.as_posix()}/index.html'

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True)
    page = ctx.new_page()
    page.goto(url)
    page.evaluate('''() => {
        document.body.classList.remove('locked');
        const gate = document.querySelector('#gate');
        if (gate) gate.style.display = 'none';
        document.querySelector('#gift').scrollIntoView();
    }''')
    page.locator('#dobDay').fill('18')
    page.locator('#dobMonth').fill('10')
    page.locator('#dobYear').fill('2004')
    page.locator('#giftUnlockBtn').click()
    page.wait_for_timeout(2500)
    sheet = page.locator('#giftLetterSheet')
    sheet.click()
    page.wait_for_timeout(600)
    
    # Scroll to show bottom of the letter
    page.evaluate('''() => {
        const bottom = document.querySelector("#giftLetterSheet").getBoundingClientRect().bottom + window.scrollY;
        window.scrollTo(0, bottom - 750);
    }''')
    page.wait_for_timeout(500)
    page.screenshot(path='screenshots/gift_review/gift_mobile_bottom.png')
    
    # Also scroll to top of the letter
    page.evaluate('''() => {
        const top = document.querySelector("#giftLetterSheet").getBoundingClientRect().top + window.scrollY;
        window.scrollTo(0, top - 20);
    }''')
    page.wait_for_timeout(500)
    page.screenshot(path='screenshots/gift_review/gift_mobile_top.png')
    browser.close()
    print('Screenshots captured!')
