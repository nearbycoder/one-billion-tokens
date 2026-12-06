"""Generates crisp vector arcade branding (logo, app icons, UI glows & rays) for One Billion Tokens.
Run: uv run --with pillow --with resvg-py --with numpy python art/ui/branding.py"""
import io, math, os
import numpy as np
from PIL import Image
import resvg_py

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '../..'))
FONT = os.path.join(ROOT, 'game/Assets/Resources/Fonts/LilitaOne.ttf')
UI_OUT = os.path.join(ROOT, 'game/Assets/Resources/UI')
ART_OUT = os.path.join(ROOT, 'game/Assets/Art')
LOGO_OUT = os.path.join(ROOT, 'art/logo')
SITE_IMG = os.path.join(ROOT, 'site/img')

for d in (UI_OUT, ART_OUT, LOGO_OUT, SITE_IMG):
    os.makedirs(d, exist_ok=True)


def render_svg(svg, w, h):
    data = bytes(resvg_py.svg_to_bytes(svg_string=svg, font_files=[FONT]))
    return Image.open(io.BytesIO(data)).convert('RGBA').resize((w, h), Image.LANCZOS)


# 1. Iconic Arcade Token Logo (1400x460)
logo_svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1400 460" width="1400" height="460">
  <defs>
    <linearGradient id="goldText" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#fff4b8"/>
      <stop offset="45%" stop-color="#ffca3a"/>
      <stop offset="100%" stop-color="#e87a14"/>
    </linearGradient>
    <linearGradient id="cyanText" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#c2fbff"/>
      <stop offset="50%" stop-color="#3ce2ff"/>
      <stop offset="100%" stop-color="#177be6"/>
    </linearGradient>
    <linearGradient id="tokenRim" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#fff2ad"/>
      <stop offset="40%" stop-color="#ffc32b"/>
      <stop offset="100%" stop-color="#b85d0a"/>
    </linearGradient>
    <linearGradient id="tokenInner" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#f7b724"/>
      <stop offset="100%" stop-color="#c76d0c"/>
    </linearGradient>
  </defs>
  <!-- Left Emblem Arcade Token -->
  <g transform="translate(185, 225)">
    <circle cx="0" cy="14" r="142" fill="#0d111e" opacity="0.72"/>
    <circle cx="0" cy="0" r="142" fill="url(#tokenRim)" stroke="#191d2e" stroke-width="14"/>
    <circle cx="0" cy="0" r="110" fill="url(#tokenInner)" stroke="#ffeb96" stroke-width="6"/>
    <circle cx="0" cy="0" r="95" fill="none" stroke="#854004" stroke-width="4" stroke-dasharray="14 10"/>
    <!-- 5-point arcade star -->
    <polygon points="0,-68 19,-22 69,-22 28,9 43,58 0,29 -43,58 -28,9 -69,-22 -19,-22"
             fill="#fff3b0" stroke="#783a05" stroke-width="7" stroke-linejoin="round"/>
    <path d="M-112,-35 A118,118 0 0,1 108,-46 C62,-62 -56,-62 -112,-35 Z" fill="#ffffff" opacity="0.28"/>
  </g>
  <!-- Title Typography -->
  <g transform="translate(360, 0)">
    <text x="12" y="198" font-family="Lilita One" font-size="146" fill="#0c101d" stroke="#0c101d" stroke-width="28" stroke-linejoin="round" letter-spacing="3">1 BILLION</text>
    <text x="12" y="186" font-family="Lilita One" font-size="146" fill="url(#goldText)" stroke="#1b1f33" stroke-width="14" stroke-linejoin="round" letter-spacing="3">1 BILLION</text>
    <text x="16" y="346" font-family="Lilita One" font-size="154" fill="#0c101d" stroke="#0c101d" stroke-width="28" stroke-linejoin="round" letter-spacing="8">TOKENS</text>
    <text x="16" y="334" font-family="Lilita One" font-size="154" fill="url(#cyanText)" stroke="#141e38" stroke-width="14" stroke-linejoin="round" letter-spacing="8">TOKENS</text>
    <!-- Neon arcade underline bar -->
    <rect x="20" y="370" width="660" height="16" rx="8" fill="#141a2b"/>
    <rect x="24" y="373" width="440" height="10" rx="5" fill="#ffca3a"/>
    <rect x="476" y="373" width="200" height="10" rx="5" fill="#3ce2ff"/>
  </g>
</svg>'''

logo = render_svg(logo_svg, 1400, 460)
logo.save(os.path.join(UI_OUT, 'logo.png'))
logo.save(os.path.join(LOGO_OUT, 'logo.png'))
logo.resize((900, 296), Image.LANCZOS).save(os.path.join(SITE_IMG, 'logo.png'))

# 2. App Icon (1024x1024 rounded & square)
icon_svg = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">
  <defs>
    <radialGradient id="bg" cx="50%" cy="38%" r="68%">
      <stop offset="0%" stop-color="#28345c"/>
      <stop offset="60%" stop-color="#14182b"/>
      <stop offset="100%" stop-color="#0a0c17"/>
    </radialGradient>
    <linearGradient id="rim" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#fff4b8"/>
      <stop offset="42%" stop-color="#ffbe26"/>
      <stop offset="100%" stop-color="#ad5208"/>
    </linearGradient>
    <linearGradient id="dish" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#f2aa1c"/>
      <stop offset="100%" stop-color="#b85c0a"/>
    </linearGradient>
  </defs>
  <rect width="1024" height="1024" fill="url(#bg)"/>
  <!-- Subtle arcade radial rays -->
  <g opacity="0.16" fill="#3ce2ff" transform="translate(512, 480)">
    ''' + ''.join(f'<polygon points="0,0 -36,-620 36,-620" transform="rotate({a})"/>' for a in range(0, 360, 30)) + '''
  </g>
  <!-- Chunky Stacked Arcade Token -->
  <g transform="translate(512, 486)">
    <ellipse cx="0" cy="70" rx="355" ry="335" fill="#060812" opacity="0.7"/>
    <circle cx="0" cy="24" r="348" fill="#803c04" stroke="#111424" stroke-width="24"/>
    <circle cx="0" cy="0" r="348" fill="url(#rim)" stroke="#14182b" stroke-width="24"/>
    <circle cx="0" cy="0" r="272" fill="url(#dish)" stroke="#ffef9e" stroke-width="14"/>
    <circle cx="0" cy="0" r="236" fill="none" stroke="#7d3b04" stroke-width="10" stroke-dasharray="28 18"/>
    <polygon points="0,-168 48,-54 170,-54 70,22 106,144 0,72 -106,144 -70,22 -170,-54 -48,-54"
             fill="#fff5b8" stroke="#6e3204" stroke-width="16" stroke-linejoin="round"/>
    <path d="M-280,-86 A292,292 0 0,1 268,-110 C150,-152 -136,-152 -280,-86 Z" fill="#ffffff" opacity="0.26"/>
  </g>
  <text x="512" y="932" font-family="Lilita One" font-size="134" text-anchor="middle" fill="#0d111e" stroke="#0d111e" stroke-width="28" stroke-linejoin="round" letter-spacing="6">1B TOKENS</text>
  <text x="512" y="924" font-family="Lilita One" font-size="134" text-anchor="middle" fill="#3ce2ff" stroke="#141e38" stroke-width="8" stroke-linejoin="round" letter-spacing="6">1B TOKENS</text>
</svg>'''

icon_sq = render_svg(icon_svg, 1024, 1024).convert('RGB')
icon_sq.save(os.path.join(ART_OUT, 'AppIconSquare.png'))
icon_sq.save(os.path.join(LOGO_OUT, 'icon.png'))
icon_sq.resize((256, 256), Image.LANCZOS).save(os.path.join(SITE_IMG, 'icon.png'))

# Rounded icon for macOS/desktop
mask_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024"><rect x="36" y="36" width="952" height="952" rx="212" fill="#fff"/></svg>'
mask = render_svg(mask_svg, 1024, 1024).split()[3]
icon_round = icon_sq.convert('RGBA')
icon_round.putalpha(mask)
icon_round.save(os.path.join(ART_OUT, 'AppIcon.png'))

# 3. Soft UI Glow & Radial Sunburst Rays textures (for banners, mastery icons, menu backdrop)
Y, X = np.mgrid[-1:1:256j, -1:1:256j]
R = np.sqrt(X * X + Y * Y)
glow_a = np.clip(1.0 - R, 0.0, 1.0) ** 2.2
glow = np.zeros((256, 256, 4), dtype=np.uint8)
glow[..., :3] = [255, 212, 92]
glow[..., 3] = (glow_a * 255).astype(np.uint8)
Image.fromarray(glow, 'RGBA').save(os.path.join(UI_OUT, 'glow.png'))

Y, X = np.mgrid[-1:1:512j, -1:1:512j]
R = np.sqrt(X * X + Y * Y)
ang = np.arctan2(Y, X)
rays_v = (0.5 + 0.5 * np.cos(ang * 16.0)) ** 2.0 * np.clip(1.0 - R, 0.0, 1.0) ** 1.3
rays = np.zeros((512, 512, 4), dtype=np.uint8)
rays[..., :3] = [255, 224, 128]
rays[..., 3] = (rays_v * 180).astype(np.uint8)
Image.fromarray(rays, 'RGBA').save(os.path.join(UI_OUT, 'rays.png'))

# Subtle diagonal arcade carbon/stripe pattern for UI headers
stripe = np.zeros((64, 64, 4), dtype=np.uint8)
for py in range(64):
    for px in range(64):
        if ((px + py) % 16) < 4:
            stripe[py, px] = [255, 206, 74, 34]
Image.fromarray(stripe, 'RGBA').save(os.path.join(UI_OUT, 'stripe.png'))

print('Generated branding, icons, and UI accents successfully.')
