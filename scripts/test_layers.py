from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    pg = browser.new_page(viewport={'width': 1280, 'height': 800})
    pg.goto('file:///d:/Happy Birthday Darling/index.html')
    pg.evaluate('''() => {
        const gate = document.getElementById('gate');
        if (gate) gate.remove();
        document.body.classList.remove('locked');
        document.body.classList.add('started');
        const hero = document.getElementById('hero');
        if (hero) hero.classList.add('in');
    }''')
    
    for sel in ['.hero-sunbeam', '.hero-light-wash', '.hero-breathe-glow', '.hero-shine']:
        hidden = pg.evaluate(f'''() => {{
            const el = document.querySelector("{sel}");
            if (!el) return "none";
            el.style.display = "none";
            return "hidden";
        }}''')
        pg.wait_for_timeout(100)
        pg.locator('#hero').screenshot(path=f'screenshots/gate_debug/no_{sel.replace(".", "")}.jpg')
        # restore
        pg.evaluate(f'() => {{ const el = document.querySelector("{sel}"); if (el) el.style.display = ""; }}')

print("Tested background layers!")
