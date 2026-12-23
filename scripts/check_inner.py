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
    
    # Hide all children of hero except hero-inner
    pg.evaluate('''() => {
        [...document.getElementById('hero').children].forEach(c => {
            if (!c.classList.contains('hero-inner')) c.style.display = 'none';
        });
    }''')
    pg.locator('#hero').screenshot(path='screenshots/gate_debug/only_inner.jpg')

print("Captured only_inner.jpg!")
