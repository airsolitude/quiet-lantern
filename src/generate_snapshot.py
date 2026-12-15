import os
import asyncio
from datetime import datetime
import pytz

from fmt import stamp
from playwright.async_api import async_playwright

async def capture_map_snapshot():
    # Setup paths
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    map_path = f"file://{os.path.join(base_dir, 'mesh_map_base.html')}"
    output_image = os.path.join(base_dir, "alert_map.png")

    # Generate current IRST timestamp
    tehran_tz = pytz.timezone('Asia/Tehran')
    current_time = datetime.now(tehran_tz).strftime('%Y-%m-%d %H:%M:%S')
    
    # Bilingual timestamp overlay
    st = stamp()
    timestamp_text = (f"Quiet Lantern<br>{st['greg']} | {st['jalali_num']} | "
                      f"{st['irst']} IRST / {st['utc']} UTC")


    print(f"Opening map: {map_path}")

    async with async_playwright() as p:
        # Launch headless browser
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(
            viewport={'width': 1200, 'height': 800} # High-res size for Telegram
        )

        # Open the local HTML file and wait for the map tiles to load
        await page.goto(map_path, wait_until="networkidle")
        
        # Give Folium an extra second to finish rendering polygons
        await page.wait_for_timeout(2000)

        # Timestamp overlay
        await page.evaluate(f"""
            const timestampDiv = document.createElement('div');
            timestampDiv.innerHTML = '{timestamp_text}';
            timestampDiv.style.cssText = [
              'position:absolute', 'top:16px', 'left:16px', 'z-index:9999',
              'background:rgba(17,20,24,0.88)', 'color:#e6e8eb',
              'padding:10px 14px', 'border:1px solid #2a3038', 'border-radius:6px',
              'font:500 15px/1.5 ui-monospace,Menlo,Consolas,monospace', 'letter-spacing:0.02em'
            ].join(';');
            document.body.appendChild(timestampDiv);
        """)

        print(f"Taking snapshot...")
        await page.screenshot(path=output_image)
        await browser.close()
        
    print(f"Snapshot saved successfully: {output_image}")

if __name__ == "__main__":
    asyncio.run(capture_map_snapshot())
