import pathlib, sys
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "index.html"
url = f"file:///{ROOT.as_posix()}/index.html"

def test_music():
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(viewport={"width": 1280, "height": 800})
        page = context.new_page()

        console_errors = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)

        page.goto(url, wait_until="networkidle")
        page.wait_for_timeout(1000)

        # 1. Initial State
        initial_check = page.evaluate('''() => {
            const btn = document.getElementById('musicBtn');
            const title = document.getElementById('musTitle');
            const sub = document.getElementById('musSub');
            return {
                hasBtn: !!btn,
                title: title ? title.textContent : null,
                sub: sub ? sub.textContent : null,
                isOff: btn ? btn.classList.contains('off') : null,
                musicOn: window.musicOn
            };
        }''')
        print("1. Initial state:", initial_check)
        assert initial_check["hasBtn"], "Music button missing"
        assert not initial_check["isOff"], "Music should not be marked off initially"

        # 2. Open Gate / Start Experience
        page.evaluate('''() => {
            const gift = document.getElementById('giftBtn');
            if (gift) gift.click();
            else if (window.startMusic) window.startMusic();
        }''')
        page.wait_for_timeout(1200)

        after_start = page.evaluate('''() => {
            const track = window.MUSIC_MGR ? window.MUSIC_MGR.getTrack() : null;
            const title = document.getElementById('musTitle');
            return {
                trackKey: track ? track.key : null,
                trackTitle: track ? track.title : null,
                uiTitle: title ? title.textContent : null,
                musicStarted: window.musicStarted
            };
        }''')
        print("2. Welcome Page Track:", after_start)
        assert after_start["trackKey"] == "welcome", "Should be welcome track"
        assert "Ve Haaniyaan" in after_start["uiTitle"], "Should display Ve Haaniyaan"

        # 3. Test Mute / Toggle
        page.locator("#musicBtn").click()
        page.wait_for_timeout(400)
        muted_state = page.evaluate('''() => ({
            isOff: document.getElementById('musicBtn').classList.contains('off'),
            store: sessionStorage.getItem('chakor-music'),
            musicOn: window.musicOn
        })''')
        print("3. Muted state:", muted_state)
        assert muted_state["isOff"], "Music button should have .off class"
        assert muted_state["store"] == "0", "sessionStorage should record '0'"

        # Unmute
        page.locator("#musicBtn").click()
        page.wait_for_timeout(400)
        unmuted_state = page.evaluate('''() => ({
            isOff: document.getElementById('musicBtn').classList.contains('off'),
            store: sessionStorage.getItem('chakor-music'),
            musicOn: window.musicOn
        })''')
        print("3b. Unmuted state:", unmuted_state)
        assert not unmuted_state["isOff"], "Music button should not have .off class"
        assert unmuted_state["store"] == "1", "sessionStorage should record '1'"

        # 4. Scroll into Gallery / Reasons
        page.evaluate('''() => {
            if (window.MUSIC_MGR) window.MUSIC_MGR.onSectionVisible('gallery');
        }''')
        page.wait_for_timeout(800)
        gallery_track = page.evaluate('''() => {
            const track = window.MUSIC_MGR.getTrack();
            const title = document.getElementById('musTitle');
            return { trackKey: track.key, title: title.textContent };
        }''')
        print("4. Gallery Track:", gallery_track)
        assert gallery_track["trackKey"] == "reasons", "Gallery should use reasons track"
        assert "Soft" in gallery_track["title"], "Should display Soft Piano"

        # 5. Open Letter in #letter
        page.evaluate('''() => {
            if (window.MUSIC_MGR) window.MUSIC_MGR.onLetterOpen();
        }''')
        page.wait_for_timeout(800)
        letter_track = page.evaluate('''() => {
            const track = window.MUSIC_MGR.getTrack();
            const title = document.getElementById('musTitle');
            return { trackKey: track.key, title: title.textContent };
        }''')
        print("5. Letter Track:", letter_track)
        assert letter_track["trackKey"] == "letter", "Letter should use emotional track"
        assert "Emotional" in letter_track["title"], "Should display Emotional Piano"

        # 6. Scroll into Finale Section
        page.evaluate('''() => {
            if (window.MUSIC_MGR) window.MUSIC_MGR.onSectionVisible('finale');
        }''')
        page.wait_for_timeout(800)
        finale_track = page.evaluate('''() => {
            const track = window.MUSIC_MGR.getTrack();
            const title = document.getElementById('musTitle');
            const fTera = document.getElementById('btnFinaleTeraYaar');
            const fNaino = document.getElementById('btnFinaleNaino');
            return {
                trackKey: track.key,
                title: title.textContent,
                pickerRemoved: document.getElementById('finaleMusicPicker') === null,
                btnTeraRemoved: document.getElementById('btnFinaleTeraYaar') === null
            };
        }''')
        print("6. Finale Default Track (Song buttons cleanly removed):", finale_track)
        assert finale_track["trackKey"] == "finale_tera_yaar", "Default finale should be Tera Yaar Hoon Main"
        assert finale_track["pickerRemoved"], "Finale music picker should be completely removed from DOM"
        assert finale_track["btnTeraRemoved"], "btnFinaleTeraYaar should be completely removed from DOM"

        # 7. Verify programmatic setFinaleChoice still works via MUSIC_MGR API
        page.evaluate('''() => {
            window.MUSIC_MGR.setFinaleChoice("naino-se-naina");
        }''')
        page.wait_for_timeout(500)
        naino_track = page.evaluate('''() => {
            const track = window.MUSIC_MGR.getTrack();
            const title = document.getElementById('musTitle');
            const pref = sessionStorage.getItem('chakor-finale-song');
            return {
                trackKey: track.key,
                title: title.textContent,
                pref: pref
            };
        }''')
        print("7. Programmatic Finale Track switch (Naino):", naino_track)
        assert naino_track["trackKey"] == "finale_naino", "Should switch to finale_naino"
        assert naino_track["pref"] == "naino-se-naina", "Pref should be stored"

        # Switch back to Tera Yaar Hoon Main
        page.evaluate('''() => {
            window.MUSIC_MGR.setFinaleChoice("tera-yaar");
        }''')
        page.wait_for_timeout(500)
        tera_track = page.evaluate('''() => {
            const track = window.MUSIC_MGR.getTrack();
            const pref = sessionStorage.getItem('chakor-finale-song');
            return { trackKey: track.key, pref: pref };
        }''')
        print("7b. Switched back to Tera Yaar:", tera_track)
        assert tera_track["trackKey"] == "finale_tera_yaar"
        assert tera_track["pref"] == "tera-yaar"

        # 8. Test Voice Note Ducking
        page.evaluate('''() => {
            window.MUSIC_MGR.duck(0.03);
        }''')
        page.wait_for_timeout(300)
        page.evaluate('''() => {
            window.MUSIC_MGR.unduck();
        }''')
        page.wait_for_timeout(300)
        print("8. Ducking and Unducking executed cleanly without errors")

        browser.close()
        print("Console errors captured:", console_errors)
        assert len(console_errors) == 0, f"Expected 0 console errors, got: {console_errors}"
        print("\nALL MUSIC SYSTEM TESTS PASSED SUCCESSFULLY! 🎀🎶")

if __name__ == "__main__":
    test_music()
