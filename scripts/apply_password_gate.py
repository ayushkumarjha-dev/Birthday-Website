import pathlib

root = pathlib.Path(__file__).resolve().parent.parent
index_path = root / "index.html"
html = index_path.read_text(encoding="utf-8")

# 1. HEAD INSERTION (Critical styles & Auth Pre-check)
head_anchor = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Caveat:wght@400;500;600;700&family=Dancing+Script:wght@500;600;700&family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500;1,600&family=Playfair+Display:ital,wght@0,600;0,700;1,600&display=swap">'

auth_head_code = """<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Caveat:wght@400;500;600;700&family=Dancing+Script:wght@500;600;700&family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500;1,600&family=Playfair+Display:ital,wght@0,600;0,700;1,600&display=swap">
<script id="authPrecheck">
  (function() {
    try {
      if (sessionStorage.getItem('chakor_bday_auth') === 'verified_2026' &&
          sessionStorage.getItem('chakor_auth_token') === '06ddf517b51d12e3e8f0d733592e45eb37ba6631b353a200f922652277ca1ca7') {
        document.documentElement.classList.add('is-unlocked');
      }
    } catch(e) {}
  })();
</script>
<style id="authCriticalStyles">
  /* 0. INSTANT FOUC PREVENTION */
  html:not(.is-unlocked) body:not(.unlocked) #garden,
  html:not(.is-unlocked) body:not(.unlocked) #fx,
  html:not(.is-unlocked) body:not(.unlocked) #progress,
  html:not(.is-unlocked) body:not(.unlocked) #eggHud,
  html:not(.is-unlocked) body:not(.unlocked) #gate,
  html:not(.is-unlocked) body:not(.unlocked) #exp,
  html:not(.is-unlocked) body:not(.unlocked) .dock,
  html:not(.is-unlocked) body:not(.unlocked) #sheet,
  html:not(.is-unlocked) body:not(.unlocked) .flora-frame,
  html:not(.is-unlocked) body:not(.unlocked) .bg,
  html:not(.is-unlocked) body:not(.unlocked) #btnRelock {
    display: none !important;
  }
  html:not(.is-unlocked) body:not(.unlocked) {
    overflow: hidden !important;
    background: #FFF5F7 !important;
  }
  html.is-unlocked #pwdGate,
  body.unlocked #pwdGate {
    display: none !important;
  }

  /* ==========================================================================
     PASSWORD GATE STYLES (Blush-pink, rose-pink, ivory, soft-white palette)
     ========================================================================== */
  #pwdGate {
    position: fixed;
    inset: 0;
    z-index: 99999;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow-y: auto;
    overflow-x: hidden;
    background: radial-gradient(130% 110% at 50% -15%, #FFF8FA 0%, #FFEBF1 46%, #F8D3DF 100%);
    font-family: var(--f-ui);
    color: #2D1424;
    padding: max(env(safe-area-inset-top, 20px), 20px) max(env(safe-area-inset-right, 16px), 16px) max(env(safe-area-inset-bottom, 20px), 20px) max(env(safe-area-inset-left, 16px), 16px);
    transition: opacity 1.1s cubic-bezier(0.22, 1, 0.36, 1), transform 1.1s cubic-bezier(0.22, 1, 0.36, 1);
  }
  #pwdGate.fade-out {
    opacity: 0 !important;
    transform: scale(1.025) !important;
    pointer-events: none !important;
  }

  .pwd-bg {
    position: fixed;
    inset: 0;
    overflow: hidden;
    pointer-events: none;
    z-index: 1;
  }
  .pwd-gradient-mesh {
    position: absolute;
    inset: 0;
    background:
      radial-gradient(circle at 18% 18%, rgba(255, 182, 204, 0.42) 0%, transparent 48%),
      radial-gradient(circle at 82% 82%, rgba(233, 182, 255, 0.38) 0%, transparent 50%),
      radial-gradient(circle at 50% 50%, rgba(255, 214, 226, 0.45) 0%, transparent 60%);
    filter: blur(44px);
    animation: pwdMeshShift 18s ease-in-out infinite alternate;
  }
  @keyframes pwdMeshShift {
    0% { transform: scale(1) translate3d(0, 0, 0); }
    50% { transform: scale(1.06) translate3d(2%, 3%, 0); }
    100% { transform: scale(1.01) translate3d(-2%, 1%, 0); }
  }

  .pwd-orb {
    position: absolute;
    border-radius: 50%;
    filter: blur(52px);
    pointer-events: none;
    opacity: 0.6;
    animation: pwdOrbFloat 24s ease-in-out infinite alternate;
  }
  .pwd-orb-1 {
    width: 60vmax; height: 60vmax;
    top: -20%; left: -15%;
    background: radial-gradient(circle, rgba(255, 159, 186, 0.52) 0%, rgba(255, 214, 226, 0.12) 65%);
  }
  .pwd-orb-2 {
    width: 55vmax; height: 55vmax;
    bottom: -15%; right: -12%;
    background: radial-gradient(circle, rgba(233, 182, 255, 0.46) 0%, rgba(207, 167, 255, 0.08) 68%);
    animation-duration: 28s; animation-delay: -7s;
  }
  .pwd-orb-3 {
    width: 44vmax; height: 44vmax;
    top: 38%; left: 32%;
    background: radial-gradient(circle, rgba(255, 240, 230, 0.65) 0%, rgba(255, 182, 204, 0.14) 62%);
    animation-duration: 20s; animation-delay: -12s;
  }
  @keyframes pwdOrbFloat {
    0% { transform: translate3d(0, 0, 0) scale(1); }
    100% { transform: translate3d(5%, 7%, 0) scale(1.14); }
  }

  .pwd-petals {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }
  .pwd-petal {
    position: absolute;
    display: inline-block;
    background: radial-gradient(circle at 35% 30%, #FFF5F7 0%, #FFB6CE 55%, #F0789E 100%);
    border-radius: 80% 0 80% 0 / 80% 0 80% 0;
    box-shadow: 0 4px 10px rgba(220, 80, 120, 0.15);
    animation: pwdPetalFall var(--dur, 11s) linear infinite;
    animation-delay: var(--del, 0s);
    opacity: var(--op, 0.7);
    transform-origin: center;
  }
  @keyframes pwdPetalFall {
    0% {
      transform: translate3d(0, -60px, 0) rotate(0deg) scale(0.9);
      opacity: 0;
    }
    10% { opacity: var(--op, 0.75); }
    90% { opacity: var(--op, 0.75); }
    100% {
      transform: translate3d(var(--drift, 40px), 105vh, 0) rotate(var(--rot, 360deg)) scale(1.1);
      opacity: 0;
    }
  }

  .pwd-hearts {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }
  .pwd-heart-float {
    position: absolute;
    bottom: -40px;
    font-size: var(--sz, 18px);
    color: var(--col, #FF8FAF);
    opacity: 0;
    animation: pwdHeartRise var(--dur, 12s) ease-in-out infinite;
    animation-delay: var(--del, 0s);
    filter: drop-shadow(0 2px 8px rgba(255, 143, 175, 0.35));
  }
  @keyframes pwdHeartRise {
    0% { transform: translate3d(0, 0, 0) scale(0.7); opacity: 0; }
    15% { opacity: 0.65; }
    85% { opacity: 0.65; }
    100% { transform: translate3d(var(--h-drift, 30px), -105vh, 0) scale(1.15); opacity: 0; }
  }

  .pwd-sparkles {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }
  .pwd-sparkle {
    position: absolute;
    width: var(--s-sz, 4px);
    height: var(--s-sz, 4px);
    border-radius: 50%;
    background: #FFF0E6;
    box-shadow: 0 0 10px rgba(255, 220, 180, 0.95), 0 0 20px rgba(255, 160, 190, 0.5);
    animation: pwdSparkleTwinkle var(--s-dur, 4s) ease-in-out infinite alternate;
    animation-delay: var(--s-del, 0s);
  }
  @keyframes pwdSparkleTwinkle {
    0% { opacity: 0.2; transform: scale(0.7) translate3d(0, 0, 0); }
    50% { opacity: 0.95; transform: scale(1.3) translate3d(4px, -6px, 0); }
    100% { opacity: 0.3; transform: scale(0.8) translate3d(-3px, 5px, 0); }
  }

  .pwd-butterfly {
    position: absolute;
    width: 48px;
    height: 36px;
    pointer-events: none;
    z-index: 2;
    filter: drop-shadow(0 4px 10px rgba(214, 64, 114, 0.18));
  }
  .pb-1 {
    top: 16%; left: -60px;
    animation: pwdFlyOne 28s cubic-bezier(0.4, 0, 0.2, 1) infinite;
  }
  .pb-2 {
    bottom: 12%; right: -60px;
    animation: pwdFlyTwo 32s cubic-bezier(0.4, 0, 0.2, 1) infinite 10s;
  }
  @keyframes pwdFlyOne {
    0% { transform: translate3d(0, 0, 0) rotate(15deg); }
    25% { transform: translate3d(35vw, 6vh, 0) rotate(8deg); }
    50% { transform: translate3d(70vw, -4vh, 0) rotate(20deg); }
    75% { transform: translate3d(105vw, 10vh, 0) rotate(12deg); }
    100% { transform: translate3d(120vw, 4vh, 0) rotate(15deg); }
  }
  @keyframes pwdFlyTwo {
    0% { transform: translate3d(0, 0, 0) rotate(-16deg); }
    30% { transform: translate3d(-40vw, -8vh, 0) rotate(-10deg); }
    60% { transform: translate3d(-75vw, 4vh, 0) rotate(-22deg); }
    100% { transform: translate3d(-120vw, -12vh, 0) rotate(-15deg); }
  }
  .pwd-bf-svg .wl {
    transform-origin: 32px 24px;
    animation: pwdWingFlap 0.32s ease-in-out infinite alternate;
  }
  .pwd-bf-svg .wr {
    transform-origin: 32px 24px;
    animation: pwdWingFlap 0.32s ease-in-out infinite alternate-reverse;
  }
  @keyframes pwdWingFlap {
    0% { transform: scaleX(1); }
    100% { transform: scaleX(0.24); }
  }

  .pwd-flora-corners {
    position: absolute;
    inset: 0;
    pointer-events: none;
    z-index: 2;
  }
  .pfc {
    position: absolute;
    display: flex;
    gap: 6px;
    opacity: 0.65;
  }
  .pfc-tl { top: 12px; left: 14px; }
  .pfc-tr { top: 12px; right: 14px; flex-direction: row-reverse; }
  .pfc-bl { bottom: 12px; left: 14px; }
  .pfc-br { bottom: 12px; right: 14px; flex-direction: row-reverse; }
  .pfc-item {
    width: clamp(34px, 7vw, 48px);
    height: clamp(34px, 7vw, 48px);
    filter: drop-shadow(0 3px 8px rgba(220, 100, 130, 0.12));
  }

  .pwd-card-wrap {
    position: relative;
    z-index: 10;
    width: 100%;
    max-width: 480px;
    margin: auto;
    display: flex;
    justify-content: center;
  }
  .pwd-card {
    width: 100%;
    background: rgba(255, 252, 253, 0.94);
    backdrop-filter: blur(28px) saturate(150%);
    -webkit-backdrop-filter: blur(28px) saturate(150%);
    border: 1.5px solid rgba(255, 255, 255, 0.95);
    border-radius: 32px;
    padding: clamp(26px, 5.5vw, 40px) clamp(20px, 4.8vw, 34px);
    box-shadow:
      0 24px 64px rgba(214, 64, 114, 0.18),
      0 8px 24px rgba(180, 50, 90, 0.08),
      inset 0 1px 0 rgba(255, 255, 255, 0.95);
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    position: relative;
    box-sizing: border-box;
  }

  .pwd-env-stage {
    position: relative;
    width: 110px;
    height: 84px;
    margin-bottom: 18px;
    perspective: 600px;
  }
  .pwd-envelope {
    position: absolute;
    inset: 0;
    border-radius: 12px;
    background: linear-gradient(145deg, #FFFDFD 0%, #FEEBF1 100%);
    box-shadow: 0 10px 24px rgba(214, 64, 114, 0.18), 0 3px 8px rgba(0, 0, 0, 0.05);
    border: 1px solid rgba(255, 214, 226, 0.85);
    animation: pwdEnvBreathe 4s ease-in-out infinite alternate;
    transform-style: preserve-3d;
    transition: filter 0.6s ease, transform 0.6s ease;
  }
  @keyframes pwdEnvBreathe {
    0% { transform: translateY(0); }
    100% { transform: translateY(-5px); }
  }
  .pwd-envelope.glow-bloom {
    filter: drop-shadow(0 0 24px rgba(255, 143, 175, 0.95)) drop-shadow(0 0 10px #FFD6E2) !important;
  }

  .pwd-env-body {
    position: absolute;
    inset: 0;
    border-radius: 12px;
    overflow: hidden;
    z-index: 2;
  }
  .pwd-env-body::before {
    content: "";
    position: absolute;
    bottom: 0; left: 0; right: 0;
    height: 0;
    border-style: solid;
    border-width: 0 55px 44px 55px;
    border-color: transparent transparent #FFECF2 transparent;
  }
  .pwd-env-body::after {
    content: "";
    position: absolute;
    bottom: 0; left: 0; top: 0;
    width: 0;
    border-style: solid;
    border-width: 42px 0 42px 55px;
    border-color: transparent transparent transparent #FFE2EB;
    opacity: 0.85;
  }

  .pwd-env-flap {
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 0;
    border-style: solid;
    border-width: 46px 55px 0 55px;
    border-color: #FFDDE7 transparent transparent transparent;
    transform-origin: top center;
    transition: transform 0.85s cubic-bezier(0.34, 1.3, 0.64, 1);
    z-index: 5;
    filter: drop-shadow(0 3px 5px rgba(214, 64, 114, 0.12));
  }
  .pwd-envelope.open .pwd-env-flap {
    transform: rotateX(175deg);
  }

  .pwd-env-seal {
    position: absolute;
    top: 36px; left: 50%;
    transform: translate(-50%, -50%);
    width: 32px; height: 32px;
    border-radius: 50%;
    background: radial-gradient(circle at 35% 30%, #FF9FBA 0%, #D64072 70%, #A8244E 100%);
    box-shadow: 0 4px 10px rgba(180, 40, 80, 0.35), inset 0 1px 1px rgba(255, 255, 255, 0.6);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #FFFDFD;
    font-size: 15px;
    font-weight: bold;
    z-index: 6;
    transition: transform 0.6s ease, opacity 0.5s ease;
  }
  .pwd-envelope.open .pwd-env-seal {
    transform: translate(-50%, -50%) scale(1.3);
    opacity: 0;
  }

  .pwd-burst-field {
    position: absolute;
    top: 50%; left: 50%;
    width: 1px; height: 1px;
    pointer-events: none;
    z-index: 20;
  }
  .pwd-burst-pt {
    position: absolute;
    font-size: var(--b-sz, 16px);
    animation: pwdBurstFly var(--b-dur, 1.2s) cubic-bezier(0.12, 0.8, 0.32, 1) forwards;
    pointer-events: none;
  }
  @keyframes pwdBurstFly {
    0% { transform: translate3d(0, 0, 0) scale(0.4) rotate(0deg); opacity: 1; }
    80% { opacity: 0.9; }
    100% { transform: translate3d(var(--b-x, 60px), var(--b-y, -60px), 0) scale(var(--b-scale, 1.2)) rotate(var(--b-rot, 180deg)); opacity: 0; }
  }

  .pwd-content {
    width: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .pwd-badge {
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #C22D56;
    margin-bottom: 8px;
  }
  .pwd-title {
    font-family: 'Playfair Display', 'Cormorant Garamond', Georgia, serif;
    font-size: clamp(26px, 6.2vw, 34px);
    font-weight: 600;
    line-height: 1.22;
    color: #2D1424;
    letter-spacing: -0.015em;
    margin: 0 0 6px 0;
  }
  .pwd-sub {
    font-family: var(--f-hand);
    font-size: clamp(19px, 4.4vw, 22px);
    font-weight: 500;
    color: #6B334E;
    line-height: 1.35;
    margin: 0 0 10px 0;
  }
  .pwd-instruction {
    font-size: 14.5px;
    font-weight: 500;
    color: #5A3344;
    line-height: 1.5;
    margin: 0 0 16px 0;
  }

  .pwd-form {
    width: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .pwd-field-wrap {
    position: relative;
    width: 100%;
  }
  .pwd-input {
    width: 100%;
    height: 52px;
    border-radius: 16px;
    background: #FFFFFF;
    border: 1.6px solid rgba(220, 140, 168, 0.45);
    padding: 0 48px 0 18px;
    font-size: 16px;
    font-family: var(--f-ui);
    color: #2D1424;
    box-shadow: inset 0 2px 4px rgba(214, 64, 114, 0.04), 0 3px 10px rgba(0, 0, 0, 0.02);
    transition: border-color 0.25s ease, box-shadow 0.25s ease;
    outline: none;
    box-sizing: border-box;
  }
  .pwd-input::placeholder {
    color: #B58A99;
    font-weight: 400;
  }
  .pwd-input:focus {
    border-color: #D64072;
    box-shadow: 0 0 0 4px rgba(255, 143, 175, 0.24), inset 0 2px 4px rgba(0, 0, 0, 0.02);
  }

  .pwd-toggle-btn {
    position: absolute;
    right: 10px;
    top: 50%;
    transform: translateY(-50%);
    width: 36px;
    height: 36px;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: center;
    color: #9E6B7C;
    background: transparent;
    border: none;
    cursor: pointer;
    transition: color 0.2s, background-color 0.2s;
    padding: 0;
  }
  .pwd-toggle-btn:hover {
    color: #D64072;
    background-color: rgba(255, 214, 226, 0.35);
  }

  @keyframes pwdShake {
    0%, 100% { transform: translateX(0); }
    15%, 45%, 75% { transform: translateX(-8px); }
    30%, 60%, 90% { transform: translateX(8px); }
  }
  .pwd-field-wrap.pwd-shake {
    animation: pwdShake 0.45s cubic-bezier(0.36, 0.07, 0.19, 0.97) both;
  }

  .pwd-error {
    min-height: 22px;
    margin-top: 8px;
    font-size: 13.5px;
    font-weight: 600;
    color: #C22D56;
    opacity: 0;
    transform: translateY(-4px);
    transition: opacity 0.25s ease, transform 0.25s ease;
    line-height: 1.4;
    text-align: center;
  }
  .pwd-error.show {
    opacity: 1;
    transform: translateY(0);
  }

  .pwd-btn {
    width: 100%;
    height: 52px;
    margin-top: 10px;
    border-radius: 16px;
    background: linear-gradient(135deg, #FF8FAF 0%, #D64072 100%);
    border: none;
    color: #FFFDFD;
    font-family: var(--f-ui);
    font-size: 16px;
    font-weight: 600;
    letter-spacing: 0.01em;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    cursor: pointer;
    box-shadow: 0 10px 24px rgba(214, 64, 114, 0.32);
    transition: transform 0.2s var(--sp), box-shadow 0.25s ease, filter 0.2s ease;
  }
  .pwd-btn:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 14px 30px rgba(214, 64, 114, 0.42);
    filter: brightness(1.04);
  }
  .pwd-btn:active:not(:disabled) {
    transform: translateY(1px);
    box-shadow: 0 5px 14px rgba(214, 64, 114, 0.3);
  }
  .pwd-btn:disabled {
    opacity: 0.65;
    cursor: not-allowed;
    transform: none;
  }
  .pwd-btn-sparkle {
    font-size: 15px;
    transition: transform 0.3s ease;
  }
  .pwd-btn:hover .pwd-btn-sparkle {
    transform: scale(1.25) rotate(15deg);
  }

  .pwd-hint {
    font-family: var(--f-hand);
    font-size: 18px;
    color: #7A3D55;
    margin-top: 15px;
    line-height: 1.3;
    text-align: center;
  }

  .relock-pill {
    position: fixed;
    top: max(env(safe-area-inset-top, 16px), 16px);
    right: max(env(safe-area-inset-right, 16px), 16px);
    z-index: 85;
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 8px 14px;
    border-radius: 999px;
    background: rgba(22, 14, 24, 0.8);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1px solid rgba(255, 255, 255, 0.16);
    color: #E8D6DE;
    font-family: var(--f-ui);
    font-size: 13px;
    font-weight: 500;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.35);
    cursor: pointer;
    transition: all 0.25s ease;
  }
  .relock-pill:hover {
    background: rgba(36, 20, 38, 0.95);
    color: #FF8FAF;
    border-color: rgba(255, 143, 175, 0.4);
    transform: translateY(-1px);
  }
</style>"""

assert head_anchor in html, "Head anchor not found"
html = html.replace(head_anchor, auth_head_code, 1)

# 2. BODY INSERTION (Password Gate HTML & Relock button)
gate_anchor = '<!-- ===================== GIFT GATE ===================== -->'

pwd_gate_html = """<!-- ===================== 0. SECRET PASSWORD GATE ===================== -->
<div id="pwdGate" class="pwd-gate" role="dialog" aria-modal="true" aria-label="A little secret place">
  <!-- Dynamic Animated Background: moving gradient, glow orbs, petals, hearts, sparkles, butterflies -->
  <div class="pwd-bg" aria-hidden="true">
    <div class="pwd-gradient-mesh"></div>
    <div class="pwd-orb pwd-orb-1"></div>
    <div class="pwd-orb pwd-orb-2"></div>
    <div class="pwd-orb pwd-orb-3"></div>

    <!-- Floating Rose Petals -->
    <div class="pwd-petals" id="pwdPetals"></div>

    <!-- Floating Hearts -->
    <div class="pwd-hearts" id="pwdHearts"></div>

    <!-- Subtle Glowing Sparkles -->
    <div class="pwd-sparkles" id="pwdSparkles"></div>

    <!-- Graceful Butterflies -->
    <div class="pwd-butterfly pb-1" aria-hidden="true">
      <svg viewBox="0 0 64 48" class="pwd-bf-svg">
        <g class="wl"><path d="M31 23C20 5 3 1 5 16c2 14 17 17 26 7z" fill="#FFB8CE"/><path d="M31 26C21 42 7 45 9 32c2-11 14-11 22-6z" fill="#E8C5F0"/></g>
        <g class="wr"><path d="M33 23C44 5 61 1 59 16c-2 14-17 17-26 7z" fill="#FFB8CE"/><path d="M33 26C43 42 57 45 55 32c-2-11-14-11-22-6z" fill="#E8C5F0"/></g>
        <ellipse cx="32" cy="24" rx="1.8" ry="8.5" fill="#7A4A56"/>
      </svg>
    </div>
    <div class="pwd-butterfly pb-2" aria-hidden="true">
      <svg viewBox="0 0 64 48" class="pwd-bf-svg">
        <g class="wl"><path d="M31 23C20 5 3 1 5 16c2 14 17 17 26 7z" fill="#FFD1DC"/><path d="M31 26C21 42 7 45 9 32c2-11 14-11 22-6z" fill="#F3D1F8"/></g>
        <g class="wr"><path d="M33 23C44 5 61 1 59 16c-2 14-17 17-26 7z" fill="#FFD1DC"/><path d="M33 26C43 42 57 45 55 32c-2-11-14-11-22-6z" fill="#F3D1F8"/></g>
        <ellipse cx="32" cy="24" rx="1.8" ry="8.5" fill="#7A4A56"/>
      </svg>
    </div>

    <!-- Delicate Corner Floral Decorations -->
    <div class="pwd-flora-corners">
      <div class="pfc pfc-tl">
        <svg class="pfc-item"><use href="#i-rose"/></svg>
        <svg class="pfc-item"><use href="#i-blossom"/></svg>
        <svg class="pfc-item"><use href="#i-leaf"/></svg>
      </div>
      <div class="pfc pfc-tr">
        <svg class="pfc-item"><use href="#i-lily"/></svg>
        <svg class="pfc-item"><use href="#i-rose"/></svg>
        <svg class="pfc-item"><use href="#i-tulip"/></svg>
      </div>
      <div class="pfc pfc-bl">
        <svg class="pfc-item"><use href="#i-peony"/></svg>
        <svg class="pfc-item"><use href="#i-lav"/></svg>
        <svg class="pfc-item"><use href="#i-leaf"/></svg>
      </div>
      <div class="pfc pfc-br">
        <svg class="pfc-item"><use href="#i-rose"/></svg>
        <svg class="pfc-item"><use href="#i-blossom"/></svg>
        <svg class="pfc-item"><use href="#i-gyps"/></svg>
      </div>
    </div>
  </div>

  <!-- Central Glassmorphic Card -->
  <div class="pwd-card-wrap">
    <div class="pwd-card" id="pwdCard">
      <!-- Sealed Love Letter Illustration with Wax Seal -->
      <div class="pwd-env-stage" id="pwdEnvStage">
        <div class="pwd-envelope" id="pwdEnvelope">
          <div class="pwd-env-body"></div>
          <div class="pwd-env-flap" id="pwdFlap"></div>
          <div class="pwd-env-seal" id="pwdSeal" aria-hidden="true">
            <span class="seal-icon">&#9825;</span>
          </div>
        </div>
        <div class="pwd-burst-field" id="pwdBurstField" aria-hidden="true"></div>
      </div>

      <!-- Text Elements & Form -->
      <div class="pwd-content">
        <span class="pwd-badge">A LITTLE SECRET PLACE &#9825;</span>
        <h1 class="pwd-title">Just for you, Chakor &#127801;</h1>
        <p class="pwd-sub">A little world made with love, meant only for you.</p>
        <p class="pwd-instruction">Enter the secret word to open your surprise.</p>

        <form class="pwd-form" id="pwdForm" onsubmit="return false;" autocomplete="off">
          <div class="pwd-field-wrap" id="pwdFieldWrap">
            <input
              type="password"
              id="pwdInput"
              class="pwd-input"
              placeholder="Your secret word..."
              autocomplete="current-password"
              spellcheck="false"
              autocorrect="off"
              autocapitalize="off"
              aria-label="Secret password"
              aria-describedby="pwdError"
              maxlength="40"
            />
            <button
              type="button"
              id="pwdToggle"
              class="pwd-toggle-btn"
              aria-label="Show password"
              title="Toggle password visibility"
            >
              <svg class="eye-icon eye-open" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                <circle cx="12" cy="12" r="3"></circle>
              </svg>
              <svg class="eye-icon eye-closed" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="display:none;">
                <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
                <line x1="1" y1="1" x2="23" y2="23"></line>
              </svg>
            </button>
          </div>

          <div id="pwdError" class="pwd-error" role="alert" aria-live="polite">
            Oops, that's not quite the secret word. Try again, sweetheart. &#9825;
          </div>

          <button type="submit" id="pwdSubmit" class="pwd-btn">
            <span class="pwd-btn-text">Unlock My Little World &#9825;</span>
            <span class="pwd-btn-sparkle">&#10024;</span>
          </button>
        </form>

        <p class="pwd-hint">Psst... only you know the way in. &#127800;</p>
      </div>
    </div>
  </div>
</div>

<button id="btnRelock" class="relock-pill" aria-label="Lock website" title="Lock website">
  <span class="relock-icon" aria-hidden="true">&#128274;</span>
  <span class="relock-text">lock &#9825;</span>
</button>

<!-- ===================== GIFT GATE ===================== -->"""

assert gate_anchor in html, "Gate anchor not found"
html = html.replace(gate_anchor, pwd_gate_html, 1)

# 3. JS LOGIC INSERTION BEFORE THE MAIN BOOT()
main_boot_anchor = """  if (unlockBtn) {
    onTap(unlockBtn, function (e) {
      if (e && e.preventDefault) e.preventDefault();
      tryUnlock();
    });
  }
}

function boot() {"""

pwd_js_impl = """  if (unlockBtn) {
    onTap(unlockBtn, function (e) {
      if (e && e.preventDefault) e.preventDefault();
      tryUnlock();
    });
  }
}

/* ===========================================================================
   PASSWORD GATE (Security & Interactive Unlock)
   =========================================================================== */
var AUTH_STORAGE_KEY = "chakor_bday_auth";
var AUTH_TOKEN_KEY = "chakor_auth_token";
var AUTH_TOKEN_VAL = "06ddf517b51d12e3e8f0d733592e45eb37ba6631b353a200f922652277ca1ca7";
var PWD_SALT = "chakor_secret_bday_22_";

function calcSha256(ascii) {
  function rightRotate(v, n) { return (v >>> n) | (v << (32 - n)); }
  var K = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2
  ];
  var H = [
    0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
  ];
  var bytes = [];
  for (var i = 0; i < ascii.length; i++) {
    var c = ascii.charCodeAt(i);
    if (c < 128) bytes.push(c);
    else if (c < 2048) { bytes.push((c >> 6) | 192); bytes.push((c & 63) | 128); }
    else { bytes.push((c >> 12) | 224); bytes.push(((c >> 6) & 63) | 128); bytes.push((c & 63) | 128); }
  }
  var bitLen = bytes.length * 8;
  bytes.push(0x80);
  while ((bytes.length % 64) !== 56) bytes.push(0);
  var hi = Math.floor(bitLen / 0x100000000);
  var lo = bitLen & 0xffffffff;
  bytes.push((hi >>> 24) & 255, (hi >>> 16) & 255, (hi >>> 8) & 255, hi & 255);
  bytes.push((lo >>> 24) & 255, (lo >>> 16) & 255, (lo >>> 8) & 255, lo & 255);

  for (var b = 0; b < bytes.length; b += 64) {
    var W = new Array(64);
    for (var t = 0; t < 16; t++) {
      W[t] = (bytes[b + t*4] << 24) | (bytes[b + t*4 + 1] << 16) | (bytes[b + t*4 + 2] << 8) | (bytes[b + t*4 + 3]);
    }
    for (var t = 16; t < 64; t++) {
      var s0 = rightRotate(W[t-15], 7) ^ rightRotate(W[t-15], 18) ^ (W[t-15] >>> 3);
      var s1 = rightRotate(W[t-2], 17) ^ rightRotate(W[t-2], 19) ^ (W[t-2] >>> 10);
      W[t] = (W[t-16] + s0 + W[t-7] + s1) | 0;
    }
    var a = H[0], e = H[1], c = H[2], d = H[3], ee = H[4], f = H[5], g = H[6], h = H[7];
    for (var t = 0; t < 64; t++) {
      var S1 = rightRotate(ee, 6) ^ rightRotate(ee, 11) ^ rightRotate(ee, 25);
      var ch = (ee & f) ^ ((~ee) & g);
      var temp1 = (h + S1 + ch + K[t] + W[t]) | 0;
      var S0 = rightRotate(a, 2) ^ rightRotate(a, 13) ^ rightRotate(a, 22);
      var maj = (a & e) ^ (a & c) ^ (e & c);
      var temp2 = (S0 + maj) | 0;
      h = g; g = f; f = ee; ee = (d + temp1) | 0;
      d = c; c = e; e = a; a = (temp1 + temp2) | 0;
    }
    H[0] = (H[0] + a) | 0; H[1] = (H[1] + e) | 0; H[2] = (H[2] + c) | 0; H[3] = (H[3] + d) | 0;
    H[4] = (H[4] + ee) | 0; H[5] = (H[5] + f) | 0; H[6] = (H[6] + g) | 0; H[7] = (H[7] + h) | 0;
  }
  var hex = '';
  for (var i = 0; i < 8; i++) {
    var v = H[i] >>> 0;
    hex += v.toString(16).padStart(8, '0');
  }
  return hex;
}

function initPasswordGate() {
  var gateEl = $("#pwdGate");
  var formEl = $("#pwdForm");
  var inputEl = $("#pwdInput");
  var submitBtn = $("#pwdSubmit");
  var toggleBtn = $("#pwdToggle");
  var errorEl = $("#pwdError");
  var fieldWrap = $("#pwdFieldWrap");
  var envelope = $("#pwdEnvelope");
  var burstField = $("#pwdBurstField");
  var relockBtn = $("#btnRelock");

  // Populate ambient background decorations
  spawnBgPetals();
  spawnBgHearts();
  spawnBgSparkles();

  var isAuth = false;
  try {
    isAuth = (sessionStorage.getItem(AUTH_STORAGE_KEY) === "verified_2026" &&
              sessionStorage.getItem(AUTH_TOKEN_KEY) === AUTH_TOKEN_VAL);
  } catch(e) {}

  if (isAuth) {
    document.documentElement.classList.add("is-unlocked");
    document.body.classList.add("unlocked");
    if (gateEl) gateEl.style.display = "none";
  } else {
    document.documentElement.classList.remove("is-unlocked");
    document.body.classList.remove("unlocked");
    if (gateEl) gateEl.style.display = "flex";
    if (inputEl) {
      setTimeout(function() {
        try { inputEl.focus(); } catch(e) {}
      }, 500);
    }
  }

  // Toggle password visibility
  if (toggleBtn && inputEl) {
    toggleBtn.addEventListener("click", function(e) {
      if (e && e.preventDefault) e.preventDefault();
      var isPwd = (inputEl.type === "password");
      inputEl.type = isPwd ? "text" : "password";
      var eyeOpen = toggleBtn.querySelector(".eye-open");
      var eyeClosed = toggleBtn.querySelector(".eye-closed");
      if (eyeOpen && eyeClosed) {
        eyeOpen.style.display = isPwd ? "none" : "block";
        eyeClosed.style.display = isPwd ? "block" : "none";
      }
      toggleBtn.setAttribute("aria-label", isPwd ? "Hide password" : "Show password");
    });
  }

  var isSubmitting = false;
  var failCount = 0;
  var lockoutTimer = null;

  function showError(msg) {
    if (!errorEl) return;
    errorEl.textContent = msg || "Oops, that's not quite the secret word. Try again, sweetheart. ♡";
    errorEl.classList.add("show");
    if (fieldWrap) {
      fieldWrap.classList.remove("pwd-shake");
      void fieldWrap.offsetWidth;
      fieldWrap.classList.add("pwd-shake");
    }
  }

  function clearError() {
    if (errorEl) {
      errorEl.classList.remove("show");
    }
  }

  function spawnBurst() {
    if (!burstField) return;
    burstField.innerHTML = "";
    var items = ["🌸", "🌹", "🌷", "✨", "♡", "💖", "🌸", "✨"];
    for (var i = 0; i < 28; i++) {
      var pt = el("span", "pwd-burst-pt");
      pt.textContent = items[i % items.length];
      var angle = (i / 28) * 2 * Math.PI + (Math.random() * 0.4 - 0.2);
      var dist = 80 + Math.random() * 140;
      var bx = Math.cos(angle) * dist;
      var by = Math.sin(angle) * dist - 25;
      var dur = (0.9 + Math.random() * 0.5).toFixed(2);
      var scale = (0.9 + Math.random() * 0.6).toFixed(2);
      var rot = ((Math.random() - 0.5) * 360).toFixed(0);
      pt.style.setProperty("--b-x", bx.toFixed(1) + "px");
      pt.style.setProperty("--b-y", by.toFixed(1) + "px");
      pt.style.setProperty("--b-dur", dur + "s");
      pt.style.setProperty("--b-scale", scale);
      pt.style.setProperty("--b-rot", rot + "deg");
      burstField.appendChild(pt);
    }
  }

  function unlockSuccess() {
    try {
      sessionStorage.setItem(AUTH_STORAGE_KEY, "verified_2026");
      sessionStorage.setItem(AUTH_TOKEN_KEY, AUTH_TOKEN_VAL);
    } catch(e) {}

    clearError();
    if (submitBtn) submitBtn.disabled = true;

    // 1. Sealed envelope glows softly
    if (envelope) {
      envelope.classList.add("glow-bloom");
    }

    // 2. Animate envelope opening
    setTimeout(function() {
      if (envelope) envelope.classList.add("open");
    }, 250);

    // 3. Gentle burst of floating hearts, rose petals, tiny sparkles
    setTimeout(function() {
      spawnBurst();
    }, 450);

    // 4. Smooth fade out of password screen & reveal website
    setTimeout(function() {
      document.documentElement.classList.add("is-unlocked");
      document.body.classList.add("unlocked");
      if (gateEl) gateEl.classList.add("fade-out");

      setTimeout(function() {
        window.dispatchEvent(new Event("resize"));
        if (typeof measureDoc === "function") measureDoc();
        if (typeof queueProgress === "function") queueProgress();
      }, 150);
    }, 750);

    // 5. Complete removal
    setTimeout(function() {
      if (gateEl) {
        gateEl.style.display = "none";
        gateEl.classList.remove("fade-out");
      }
      if (submitBtn) submitBtn.disabled = false;
      isSubmitting = false;
    }, 1600);
  }

  function validatePassword() {
    if (isSubmitting) return;
    var rawVal = inputEl ? inputEl.value : "";

    var attemptHash = calcSha256(PWD_SALT + rawVal);
    if (attemptHash === AUTH_TOKEN_VAL) {
      isSubmitting = true;
      failCount = 0;
      unlockSuccess();
    } else {
      isSubmitting = true;
      failCount++;
      showError("Oops, that's not quite the secret word. Try again, sweetheart. ♡");
      if (submitBtn) submitBtn.disabled = true;

      if (failCount >= 5) {
        showError("Please wait a few seconds before trying again... ♡");
        lockoutTimer = setTimeout(function() {
          if (submitBtn) submitBtn.disabled = false;
          isSubmitting = false;
          clearError();
        }, 3000);
      } else {
        setTimeout(function() {
          if (submitBtn) submitBtn.disabled = false;
          isSubmitting = false;
        }, 450);
      }
    }
  }

  if (formEl) {
    formEl.addEventListener("submit", function(e) {
      if (e && e.preventDefault) e.preventDefault();
      validatePassword();
    });
  }

  if (submitBtn) {
    submitBtn.addEventListener("click", function(e) {
      if (e && e.preventDefault) e.preventDefault();
      validatePassword();
    });
  }

  if (inputEl) {
    inputEl.addEventListener("keydown", function(e) {
      if (e.key === "Enter") {
        if (e && e.preventDefault) e.preventDefault();
        validatePassword();
      }
    });
    inputEl.addEventListener("input", function() {
      if (errorEl && errorEl.classList.contains("show")) {
        clearError();
      }
    });
  }

  // Re-lock website button
  if (relockBtn) {
    relockBtn.addEventListener("click", function(e) {
      if (e && e.preventDefault) e.preventDefault();
      try {
        sessionStorage.removeItem(AUTH_STORAGE_KEY);
        sessionStorage.removeItem(AUTH_TOKEN_KEY);
      } catch(err) {}

      if (window.MUSIC_MGR && typeof MUSIC_MGR.pause === "function") {
        MUSIC_MGR.pause();
      }

      document.documentElement.classList.remove("is-unlocked");
      document.body.classList.remove("unlocked");
      if (gateEl) {
        gateEl.style.display = "flex";
        gateEl.classList.remove("fade-out");
        if (envelope) {
          envelope.classList.remove("glow-bloom");
          envelope.classList.remove("open");
        }
        if (burstField) burstField.innerHTML = "";
        if (inputEl) {
          inputEl.value = "";
          inputEl.type = "password";
          var eyeOpen = toggleBtn ? toggleBtn.querySelector(".eye-open") : null;
          var eyeClosed = toggleBtn ? toggleBtn.querySelector(".eye-closed") : null;
          if (eyeOpen && eyeClosed) { eyeOpen.style.display = "block"; eyeClosed.style.display = "none"; }
          clearError();
          setTimeout(function() { try { inputEl.focus(); } catch(e) {} }, 300);
        }
      }
      window.scrollTo(0, 0);
    });
  }
}

function spawnBgPetals() {
  var con = $("#pwdPetals");
  if (!con || con.children.length) return;
  var frag = document.createDocumentFragment();
  for (var i = 0; i < 14; i++) {
    var p = el("span", "pwd-petal");
    var left = (Math.random() * 94 + 3).toFixed(1);
    var dur = (9 + Math.random() * 8).toFixed(1);
    var del = (-Math.random() * 15).toFixed(1);
    var drift = ((Math.random() - 0.5) * 80).toFixed(0);
    var rot = (180 + Math.random() * 360).toFixed(0);
    var w = (10 + Math.random() * 8).toFixed(0);
    var h = (w * 1.35).toFixed(0);
    var op = (0.5 + Math.random() * 0.35).toFixed(2);
    p.style.cssText = "left:" + left + "%;width:" + w + "px;height:" + h + "px;--dur:" + dur + "s;--del:" + del + "s;--drift:" + drift + "px;--rot:" + rot + "deg;--op:" + op + ";";
    frag.appendChild(p);
  }
  con.appendChild(frag);
}

function spawnBgHearts() {
  var con = $("#pwdHearts");
  if (!con || con.children.length) return;
  var frag = document.createDocumentFragment();
  var cols = ["#FF8FAF", "#FFB3C6", "#E8A2D8", "#F7CAD0"];
  for (var i = 0; i < 8; i++) {
    var h = el("span", "pwd-heart-float");
    h.textContent = (i % 3 === 0) ? "🌸" : "♡";
    var left = (Math.random() * 90 + 5).toFixed(1);
    var dur = (11 + Math.random() * 7).toFixed(1);
    var del = (-Math.random() * 12).toFixed(1);
    var drift = ((Math.random() - 0.5) * 60).toFixed(0);
    var sz = (14 + Math.random() * 8).toFixed(0);
    var col = cols[i % cols.length];
    h.style.cssText = "left:" + left + "%;--dur:" + dur + "s;--del:" + del + "s;--h-drift:" + drift + "px;--sz:" + sz + "px;--col:" + col + ";";
    frag.appendChild(h);
  }
  con.appendChild(frag);
}

function spawnBgSparkles() {
  var con = $("#pwdSparkles");
  if (!con || con.children.length) return;
  var frag = document.createDocumentFragment();
  for (var i = 0; i < 16; i++) {
    var s = el("span", "pwd-sparkle");
    var left = (Math.random() * 95 + 2).toFixed(1);
    var top = (Math.random() * 95 + 2).toFixed(1);
    var dur = (3 + Math.random() * 4).toFixed(1);
    var del = (-Math.random() * 5).toFixed(1);
    var sz = (3 + Math.random() * 3).toFixed(1);
    s.style.cssText = "left:" + left + "%;top:" + top + "%;--s-dur:" + dur + "s;--s-del:" + del + "s;--s-sz:" + sz + "px;";
    frag.appendChild(s);
  }
  con.appendChild(frag);
}

function boot() {"""

assert main_boot_anchor in html, "Main boot anchor not found"
html = html.replace(main_boot_anchor, pwd_js_impl, 1)

# 4. CALL initPasswordGate() in boot()
boot_body_anchor = "    buildChapters();\n    bindUI();\n    setTimeout(function () { FX.size(); measureDoc(); queueProgress(); }, 1400);"
boot_body_call = "    buildChapters();\n    bindUI();\n    initPasswordGate();\n    setTimeout(function () { FX.size(); measureDoc(); queueProgress(); }, 1400);"

assert boot_body_anchor in html, "Boot body anchor not found"
html = html.replace(boot_body_anchor, boot_body_call, 1)

index_path.write_text(html, encoding="utf-8")
print("SUCCESS: index.html correctly updated with Password Gate at main boot scope!")
