"""Shared colours and fonts for the profile graphics."""
import base64
from pathlib import Path

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"

THEMES = {
    "dark": dict(
        bg="#10201f", panel="#1a302e", ink="#f3eddc", mut="#9fb3a8", laser="#ffd36b",
        water="#4fa3a5", alert="#e2603f",
        ramp=["#2f5e5c", "#3f8276", "#74a57a", "#b9bd74", "#e6b45a", "#e58a45", "#e2603f", "#fff3dc"],
    ),
    "light": dict(
        bg="#f4efe1", panel="#e6dfcb", ink="#17302e", mut="#5b7069", laser="#c4471f",
        water="#3f8f92", alert="#b83d24",
        ramp=["#8fb5ad", "#5c9a8c", "#4f8558", "#8f9434", "#c98f1f", "#cc6a22", "#b83d24", "#6d1a17"],
    ),
}


def font_css():
    """Images on GitHub can't load web fonts, so the font travels inside each SVG."""
    css = ""
    for weight in (400, 800):
        data = base64.b64encode((FONTS / f"overpass-latin-{weight}-normal.woff2").read_bytes()).decode()
        css += (f"@font-face{{font-family:O;font-weight:{weight};"
                f"src:url(data:font/woff2;base64,{data})}}")
    return css


def svg(width, height, theme, label, css, body):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{label}">'
        f"<style>{font_css()}text{{font-family:O,sans-serif;fill:{theme['ink']}}}"
        f".m{{fill:{theme['mut']}}}{css}"
        "@media(prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
        f'<rect width="{width}" height="{height}" rx="14" fill="{theme["bg"]}"/>{body}</svg>'
    )
