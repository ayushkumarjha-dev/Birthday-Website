from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    ctx = browser.new_context(viewport={'width': 1280, 'height': 800})
    ctx.add_init_script("sessionStorage.setItem('chakor_bday_auth', 'verified_2026'); sessionStorage.setItem('chakor_auth_token', 'a15d9df190a18ee169c46e67a91d4d3862c2e70e8a1a952e27b55cdec78a133b');")
    pg = ctx.new_page()
    pg.goto('file:///d:/Happy Birthday Darling/index.html')
    pg.evaluate('''() => {
        const gate = document.getElementById('gate');
        if (gate) gate.remove();
        document.body.classList.remove('locked');
        document.body.classList.add('started');
        const hero = document.getElementById('hero');
        if (hero) hero.classList.add('in');
        
        // Hide heroAgeOrb completely
        const orb = document.getElementById('heroAgeOrb');
        if (orb) orb.style.display = 'none';
    }''')
    pg.locator('#hero').screenshot(path='screenshots/gate_debug/no_orb.jpg')
    
    # Now restore orb, but remove age-orb class
    pg.evaluate('''() => {
        const orb = document.getElementById('heroAgeOrb');
        if (orb) {
            orb.style.display = '';
            orb.className = 'hero-photo-container';
        }
    }''')
    pg.locator('#hero').screenshot(path='screenshots/gate_debug/clean_orb.jpg')

print("Captured no_orb and clean_orb!")
