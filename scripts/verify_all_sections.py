from playwright.sync_api import sync_playwright
import pathlib, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path('.').resolve()
url = f'file:///{ROOT.as_posix()}/index.html'

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={'width': 1280, 'height': 800})
    page = ctx.new_page()

    console_errors = []
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

    page.goto(url)
    page.wait_for_load_state('networkidle')

    checks = page.evaluate('''() => {
        const sections = [
            'hero', 'cake', 'gallery', 'roseMemory', 'story',
            'reasons', 'sky', 'capsule', 'unsaid', 'counter',
            'voice', 'letter', 'scratch', 'finale'
        ];
        const status = {};
        sections.forEach(id => {
            const el = document.getElementById(id);
            status[id] = !!el;
        });

        // 22 reasons check
        const reasonCards = document.querySelectorAll('.scene');
        const reasonCount = reasonCards.length;

        // Chapters check
        const chaptersBtn = document.getElementById('chaptersBtn');
        const sheet = document.getElementById('sheet');
        const sheetItems = document.querySelectorAll('#sheetList .sheet-item');

        // Gallery check
        const galleryCards = document.querySelectorAll('#rail .polaroid');
        const realImgs = document.querySelectorAll('#rail .polaroid img');

        // Cake candles
        const candles = document.querySelectorAll('#candles .candle');

        return {
            sectionStatus: status,
            reasonsCount: reasonCount,
            hasChaptersBtn: !!chaptersBtn,
            sheetItemsCount: sheetItems.length,
            galleryCardsCount: galleryCards.length,
            realImgsCount: realImgs.length,
            candlesCount: candles.length
        };
    }''')

    print("Site Integrity Checks:", checks)

    # Unlock gate first
    page.evaluate('''() => {
        sessionStorage.setItem('chakor_bday_auth', 'verified_2026');
        sessionStorage.setItem('chakor_auth_token', 'a15d9df190a18ee169c46e67a91d4d3862c2e70e8a1a952e27b55cdec78a133b');
        document.documentElement.classList.add('is-unlocked');
        document.body.classList.add('unlocked');
        document.body.classList.remove('locked');
        const pwdGate = document.querySelector('#pwdGate');
        if (pwdGate) pwdGate.style.display = 'none';
        const gate = document.querySelector('#gate');
        if (gate) gate.style.display = 'none';
    }''')
    page.wait_for_timeout(500)

    # Test little moments sheet open
    page.locator('#chaptersBtn').click()
    page.wait_for_timeout(400)
    sheet_open = page.evaluate("() => document.getElementById('sheet').classList.contains('open')")
    print("Little moments sheet opened:", sheet_open)

    # Close sheet
    page.locator('#sheetClose').click()
    page.wait_for_timeout(300)

    # Test gallery lightbox opening and closing
    page.evaluate('''() => {
        document.body.classList.remove('locked');
        const gate = document.querySelector('#gate');
        if (gate) gate.style.display = 'none';
        document.querySelector('#gallery').scrollIntoView();
    }''')
    page.locator('#rail .polaroid').nth(0).click()
    page.wait_for_timeout(500)
    lb_open = page.evaluate("() => document.getElementById('galleryLightbox').classList.contains('open')")
    print("Gallery Lightbox opened:", lb_open)

    # Keyboard close lightbox
    page.keyboard.press('Escape')
    page.wait_for_timeout(400)
    lb_closed = page.evaluate("() => !document.getElementById('galleryLightbox').classList.contains('open')")
    print("Gallery Lightbox closed with Escape:", lb_closed)

    browser.close()
    print("Console errors:", console_errors)
