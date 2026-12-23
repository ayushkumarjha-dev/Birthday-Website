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
    
    for sel in ['.bg', '.vig', '#meadow', '#garden', '#fx']:
        pg.evaluate(f'''() => {{
            const el = document.querySelector("{sel}");
            if (el) el.style.display = "none";
        }}''')
        pg.locator('#hero').screenshot(path=f'screenshots/gate_debug/hide_{sel.replace("#", "").replace(".", "")}.jpg')
        # keep it hidden or restore
        pg.evaluate(f'''() => {{
            const el = document.querySelector("{sel}");
            if (el) el.style.display = "";
        }}''')

print("Captured body backgrounds test!")
