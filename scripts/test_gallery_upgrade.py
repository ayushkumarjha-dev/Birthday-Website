from playwright.sync_api import sync_playwright
import pathlib, os, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path('.').resolve()
url = f'file:///{ROOT.as_posix()}/index.html'

os.makedirs('screenshots/gallery_upgrade', exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(viewport={'width': 1280, 'height': 800})
    page = ctx.new_page()

    console_errors = []
    page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

    page.goto(url)
    page.wait_for_load_state('networkidle')

    # Unlock gate and jump to gallery
    page.evaluate('''() => {
        document.body.classList.remove('locked');
        const gate = document.querySelector('#gate');
        if (gate) gate.style.display = 'none';
        const gal = document.querySelector('#gallery');
        if (gal) gal.scrollIntoView({ block: 'center' });
    }''')
    page.wait_for_timeout(1000)

    # Check images status
    info = page.evaluate('''() => {
        const cards = document.querySelectorAll('#rail .polaroid');
        const imgs = document.querySelectorAll('#rail .polaroid img');
        const loaded = Array.from(imgs).map(img => ({
            src: img.src,
            alt: img.alt,
            naturalWidth: img.naturalWidth,
            naturalHeight: img.naturalHeight,
            complete: img.complete
        }));
        const titles = Array.from(document.querySelectorAll('#rail .polaroid .cap-meta')).map(e => e.innerText);
        const caps = Array.from(document.querySelectorAll('#rail .polaroid .cap-text')).map(e => e.innerText);
        const notes = Array.from(document.querySelectorAll('#rail .polaroid .pnote')).map(e => e.innerText);
        return {
            totalCards: cards.length,
            totalImages: imgs.length,
            loaded: loaded,
            titles: titles,
            caps: caps,
            notes: notes
        };
    }''')
    print("Gallery Info:", info)

    # Capture desktop screenshot
    page.screenshot(path='screenshots/gallery_upgrade/upgraded_gallery_desktop.png')
    print("Saved upgraded_gallery_desktop.png")

    # Test Lightbox Click on Card 1 (Photo 01)
    card1 = page.locator('#rail .polaroid').first
    card1.click()
    page.wait_for_timeout(800)

    # Check lightbox visible and details
    lb_info = page.evaluate('''() => {
        const lb = document.querySelector('#galleryLightbox');
        const img = document.querySelector('#galLbImg');
        const title = document.querySelector('#galLbTitle');
        const idx = document.querySelector('#galLbIdx');
        const cap = document.querySelector('#galLbCap');
        return {
            isOpen: lb && lb.classList.contains('open'),
            src: img ? img.src : '',
            naturalWidth: img ? img.naturalWidth : 0,
            title: title ? title.innerText : '',
            idx: idx ? idx.innerText : '',
            cap: cap ? cap.innerText : ''
        };
    }''')
    print("Lightbox Info on Card 1:", lb_info)
    page.screenshot(path='screenshots/gallery_upgrade/lightbox_card1.png')

    # Click Next in Lightbox
    page.locator('#galLbNext').click()
    page.wait_for_timeout(600)
    lb_info2 = page.evaluate('''() => {
        const title = document.querySelector('#galLbTitle');
        const idx = document.querySelector('#galLbIdx');
        const cap = document.querySelector('#galLbCap');
        return {
            title: title ? title.innerText : '',
            idx: idx ? idx.innerText : '',
            cap: cap ? cap.innerText : ''
        };
    }''')
    print("Lightbox Info after Next:", lb_info2)
    page.screenshot(path='screenshots/gallery_upgrade/lightbox_card2.png')

    # Close Lightbox
    page.locator('#galLbClose').click()
    page.wait_for_timeout(500)

    # Mobile test
    ctx_m = browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True)
    page_m = ctx_m.new_page()
    page_m.goto(url)
    page_m.wait_for_load_state('networkidle')
    page_m.evaluate('''() => {
        document.body.classList.remove('locked');
        const gate = document.querySelector('#gate');
        if (gate) gate.style.display = 'none';
        const gal = document.querySelector('#gallery');
        if (gal) gal.scrollIntoView({ block: 'center' });
    }''')
    page_m.wait_for_timeout(1000)
    page_m.screenshot(path='screenshots/gallery_upgrade/upgraded_gallery_mobile.png')
    print("Saved upgraded_gallery_mobile.png")

    # Mobile Lightbox test
    page_m.locator('#rail .polaroid').nth(2).click()
    page_m.wait_for_timeout(800)
    page_m.screenshot(path='screenshots/gallery_upgrade/upgraded_lightbox_mobile.png')
    print("Saved upgraded_lightbox_mobile.png")

    browser.close()
    print("All tests completed! Console errors:", console_errors)
