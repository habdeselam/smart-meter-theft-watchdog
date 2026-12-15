from __future__ import annotations

import pathlib
import time
import urllib.request
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "presentation" / "assets"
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


def main():
    print("Waiting for FastAPI (:8000) and Next.js (:3000)...")
    if not wait_for_url("http://127.0.0.1:8000/api/health", timeout=90):
        raise RuntimeError("FastAPI backend did not respond on :8000 within 90s")
    if not wait_for_url("http://localhost:3000/queue", timeout=90):
        raise RuntimeError("Next.js frontend did not respond on :3000 within 90s")
    print("Both servers online!")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=[
                "--use-gl=angle",
                "--use-angle=swiftshader",
                "--enable-webgl",
                "--ignore-gpu-blocklist",
            ],
        )
        context = browser.new_context(
            viewport={"width": 1440, "height": 900},
            device_scale_factor=2,
            color_scheme="light",
        )
        page = context.new_page()

        # Ensure light theme persisted in localStorage
        page.goto("http://localhost:3000/overview", wait_until="domcontentloaded", timeout=60000)
        page.evaluate("window.localStorage.setItem('smw-theme', 'light'); document.documentElement.classList.remove('dark');")

        # 1. Audit Queue & ROI (/queue)
        print("Capturing /queue ...")
        page.goto("http://localhost:3000/queue", wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(3500)
        page.screenshot(path=str(OUT_DIR / "app_queue.png"), full_page=False)
        print("Saved app_queue.png")

        # 2. Meter Inspector (/inspector) — pick a High-Risk meter if queryable, else default
        print("Capturing /inspector ...")
        # Query top high-risk meter ID from API so screenshot shows compelling forensics
        target_id = None
        try:
            import json
            req = urllib.request.Request(
                "http://127.0.0.1:8000/api/batch/score",
                data=json.dumps({"scope": "val", "top_k": 5, "max_budget": 100}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
                if data.get("queue"):
                    target_id = data["queue"][0]["cons_no"]
                    print("Top ranked meter:", target_id)
        except Exception as exc:
            print("Could not query top meter:", exc)

        insp_url = f"http://localhost:3000/inspector?id={target_id}" if target_id else "http://localhost:3000/inspector"
        page.goto(insp_url, wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(4000)
        page.screenshot(path=str(OUT_DIR / "app_inspector.png"), full_page=False)
        print("Saved app_inspector.png")

        # 3. 3D Feeder Digital Twin (/grid-3d) with fallback check
        print("Capturing /grid-3d ...")
        page.goto("http://localhost:3000/grid-3d", wait_until="networkidle", timeout=90000)
        has_canvas = page.locator("canvas").count() > 0
        page.wait_for_timeout(5000)
        grid_path = OUT_DIR / "app_grid3d.png"
        page.screenshot(path=str(grid_path), full_page=False)
        print(f"Saved app_grid3d.png (has_canvas={has_canvas})")

        # Also capture /models as crisp fallback reference just in case WebGL canvas is blank
        print("Capturing /models fallback ...")
        page.goto("http://localhost:3000/models", wait_until="networkidle", timeout=90000)
        page.wait_for_timeout(3000)
        page.screenshot(path=str(OUT_DIR / "app_models.png"), full_page=False)
        print("Saved app_models.png")

        browser.close()
    print("Done capturing screenshots.")


if __name__ == "__main__":
    main()
