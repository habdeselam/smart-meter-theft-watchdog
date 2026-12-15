from __future__ import annotations

import pathlib
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "presentation" / "assets_pptx"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def wait_for_url(url: str, timeout: int = 90) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(1.5)
    return False


HIDE_NEXT_DEV_JS = """
() => {
  const style = document.createElement('style');
  style.textContent = `
    nextjs-portal,
    [data-nextjs-toast],
    [data-next-badge-root],
    #__next-build-watcher,
    #next-logo {
      display: none !important;
      opacity: 0 !important;
      visibility: hidden !important;
    }
  `;
  document.head.appendChild(style);
  document.querySelectorAll('nextjs-portal, [data-next-badge-root], [data-nextjs-toast]').forEach(el => el.remove());
}
"""


def main():
    if not wait_for_url("http://127.0.0.1:8000/api/health", timeout=90):
        raise RuntimeError("FastAPI not ready on :8000")
    if not wait_for_url("http://localhost:3000/queue", timeout=90):
        raise RuntimeError("Next.js not ready on :3000")

    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2, color_scheme="light")
        page = ctx.new_page()

        # 1. /queue clean
        page.goto("http://localhost:3000/queue", wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(3200)
        page.evaluate(HIDE_NEXT_DEV_JS)
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT_DIR / "app_queue_clean.png"), full_page=False)
        print("Saved app_queue_clean.png")

        # 2. /models PSI drift card zoomed cleanly (readable from back row!)
        page.goto("http://localhost:3000/models", wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(3000)
        page.evaluate(HIDE_NEXT_DEV_JS)
        page.wait_for_timeout(200)
        # Crop strictly to the main PSI Drift Monitor panel (skip sidebar for big readable bars)
        page.screenshot(
            path=str(OUT_DIR / "app_models_psi_crop.png"),
            clip={"x": 270, "y": 152, "width": 1140, "height": 470},
        )
        print("Saved app_models_psi_crop.png")

        # 3. /inspector clean
        page.goto("http://localhost:3000/inspector", wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(3500)
        page.evaluate(HIDE_NEXT_DEV_JS)
        page.wait_for_timeout(200)
        page.screenshot(path=str(OUT_DIR / "app_inspector_clean.png"), full_page=False)
        print("Saved app_inspector_clean.png")

        b.close()


if __name__ == "__main__":
    main()
