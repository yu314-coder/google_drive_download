#!/usr/bin/env python3
"""
============================================================
Google Drive View-Only PDF Downloader (Python + Selenium)
============================================================

Downloads view-only PDFs from Google Drive by rendering pages
in a real browser and capturing them as images.

Requirements:
    pip install selenium Pillow

Usage:
    python drive_pdf_downloader.py

    Then enter the Google Drive URL when prompted.

============================================================
"""

import json
import os
import re
import sys
import time
import base64

try:
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.support.ui import WebDriverWait
except ImportError:
    print("=" * 50)
    print("  Missing dependencies! Install with:")
    print("  pip install selenium Pillow")
    print("=" * 50)
    sys.exit(1)


HTML_UI = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    background: #1a1a2e; color: #e0e0e0; padding: 28px 32px;
    display: flex; flex-direction: column; height: 100vh;
  }
  h1 { font-size: 1.3em; margin-bottom: 6px; color: #fff; }
  .subtitle { font-size: 0.85em; color: #888; margin-bottom: 20px; }
  .input-row { display: flex; gap: 10px; margin-bottom: 14px; }
  .options-row { display: flex; gap: 16px; margin-bottom: 14px; align-items: center; flex-wrap: wrap; }
  .options-row label { font-size: 0.85em; color: #aaa; display: flex; align-items: center; gap: 6px; }
  input[type=text] {
    flex: 1; padding: 10px 14px; border-radius: 8px; border: 1px solid #333;
    background: #16213e; color: #e0e0e0; font-size: 0.95em; outline: none;
  }
  input[type=text]:focus { border-color: #0f3460; }
  input[type=number], select {
    padding: 6px 10px; border-radius: 6px; border: 1px solid #333;
    background: #16213e; color: #e0e0e0; font-size: 0.85em; outline: none;
    width: 70px;
  }
  select { width: auto; }
  button {
    padding: 10px 24px; border-radius: 8px; border: none;
    background: #0f3460; color: #fff; font-weight: 600; font-size: 0.95em;
    cursor: pointer; white-space: nowrap;
  }
  button:hover { background: #1a5276; }
  button:disabled { opacity: 0.5; cursor: not-allowed; }
  #status {
    font-weight: 600; font-size: 0.95em; margin-bottom: 8px;
    min-height: 1.4em; color: #5dade2;
  }
  #log {
    flex: 1; background: #0f0f23; border-radius: 8px; padding: 12px 16px;
    overflow-y: auto; font-family: 'Consolas', 'Courier New', monospace;
    font-size: 0.82em; line-height: 1.6; color: #aaa; white-space: pre-wrap;
  }
</style>
</head>
<body>
  <h1>Google Drive PDF Downloader</h1>
  <p class="subtitle">Paste a Google Drive view-only PDF link and click Download.</p>
  <div class="input-row">
    <input type="text" id="url" placeholder="https://drive.google.com/file/d/...">
    <button id="btn" onclick="startDownload()" disabled>Download</button>
  </div>
  <div class="options-row">
    <label>Quality:
      <select id="quality">
        <option value="60">Low (60)</option>
        <option value="75">Medium (75)</option>
        <option value="92" selected>High (92)</option>
        <option value="100">Max (100)</option>
      </select>
    </label>
    <label>Scale:
      <select id="scale">
        <option value="0.5">50%</option>
        <option value="0.7">70%</option>
        <option value="0.9" selected>90%</option>
        <option value="1.0">100%</option>
      </select>
    </label>
  </div>
  <div id="status"></div>
  <div id="log"></div>
<script>
  window.addEventListener('pywebviewready', function() {
    document.getElementById('btn').disabled = false;
  });

  function updateProgress(msg) {
    document.getElementById('status').textContent = msg;
    var log = document.getElementById('log');
    log.textContent += msg + '\\n';
    log.scrollTop = log.scrollHeight;
  }

  function startDownload() {
    var url = document.getElementById('url').value.trim();
    if (!url) { alert('Please enter a URL.'); return; }
    var btn = document.getElementById('btn');
    btn.disabled = true;
    document.getElementById('status').textContent = 'Starting...';
    document.getElementById('log').textContent = '';
    var opts = {
      quality: parseInt(document.getElementById('quality').value),
      scale: parseFloat(document.getElementById('scale').value)
    };
    pywebview.api.download(url, opts).then(function(result) {
      if (result.success) {
        updateProgress('Done! Saved to: ' + result.path);
      } else {
        updateProgress('Error: ' + result.error);
      }
      btn.disabled = false;
    });
  }
</script>
</body>
</html>
"""


def extract_file_id(url: str) -> str:
    """Extract file ID from various Google Drive URL formats."""
    patterns = [
        r"/file/d/([a-zA-Z0-9_-]+)",
        r"id=([a-zA-Z0-9_-]+)",
        r"^([a-zA-Z0-9_-]{20,})$",
    ]
    for p in patterns:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return None


def build_pdf(jpeg_buffers: list) -> bytes:
    """
    Build a valid PDF file from a list of JPEG image buffers.
    Each item: {'data': bytes, 'width': int, 'height': int}
    No external PDF library needed.
    """
    num_pages = len(jpeg_buffers)
    chunks = []
    offsets = {}
    current_offset = 0

    def write(s: str):
        nonlocal current_offset
        b = s.encode("latin-1")
        chunks.append(b)
        current_offset += len(b)

    def write_bytes(b: bytes):
        nonlocal current_offset
        chunks.append(b)
        current_offset += len(b)

    def mark_obj(n: int):
        offsets[n] = current_offset

    # Header
    write("%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")

    # Obj 1: Catalog
    mark_obj(1)
    write("1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")

    # Obj 2: Pages
    kid_refs = " ".join(f"{3 + i * 3} 0 R" for i in range(num_pages))
    mark_obj(2)
    write(f"2 0 obj\n<< /Type /Pages /Kids [{kid_refs}] /Count {num_pages} >>\nendobj\n")

    # Each page: Page obj + Image XObject + Content stream
    for i in range(num_pages):
        page_obj = 3 + i * 3
        img_obj = page_obj + 1
        content_obj = page_obj + 2
        img = jpeg_buffers[i]

        page_w = 595.28
        page_h = page_w * (img["height"] / img["width"])

        content_str = f"q\n{page_w:.2f} 0 0 {page_h:.2f} 0 0 cm\n/Img{i} Do\nQ\n"
        content_bytes = content_str.encode("latin-1")
        jpeg_data = img["data"]

        # Page
        mark_obj(page_obj)
        write(
            f"{page_obj} 0 obj\n<< /Type /Page /Parent 2 0 R "
            f"/MediaBox [0 0 {page_w:.2f} {page_h:.2f}] "
            f"/Contents {content_obj} 0 R "
            f"/Resources << /XObject << /Img{i} {img_obj} 0 R >> >> "
            f">>\nendobj\n"
        )

        # Image XObject (JPEG with DCTDecode)
        mark_obj(img_obj)
        write(
            f"{img_obj} 0 obj\n<< /Type /XObject /Subtype /Image "
            f"/Width {img['width']} /Height {img['height']} "
            f"/ColorSpace /DeviceRGB /BitsPerComponent 8 "
            f"/Filter /DCTDecode /Length {len(jpeg_data)} >>\nstream\n"
        )
        write_bytes(jpeg_data)
        write("\nendstream\nendobj\n")

        # Content stream
        mark_obj(content_obj)
        write(
            f"{content_obj} 0 obj\n<< /Length {len(content_bytes)} >>\nstream\n"
        )
        write_bytes(content_bytes)
        write("\nendstream\nendobj\n")

    # Cross-reference table
    xref_offset = current_offset
    total_objs = 2 + num_pages * 3 + 1
    write("xref\n")
    write(f"0 {total_objs}\n")
    write("0000000000 65535 f \n")
    for n in range(1, total_objs):
        write(f"{offsets[n]:010d} 00000 n \n")

    # Trailer
    write(f"trailer\n<< /Size {total_objs} /Root 1 0 R >>\n")
    write(f"startxref\n{xref_offset}\n%%EOF\n")

    return b"".join(chunks)


def download_drive_pdf(
    url: str,
    output_path: str = None,
    scale: float = 0.9,
    jpeg_quality: int = 92,
    headless: bool = True,
    progress_callback=None,
    save_path_callback=None,
):
    """
    Download a view-only PDF from Google Drive.

    Args:
        url:                Google Drive file URL or file ID
        output_path:        Output file path (default: auto from title)
        scale:              Image scale factor 0.5-1.0 (default 0.9 = ~170 DPI)
        jpeg_quality:       JPEG quality 1-100 (default 92 = visually lossless)
        headless:           Run Chrome without a visible window (default True)
        progress_callback:  Optional callable(str) for progress messages
        save_path_callback: Optional callable(str) -> str|None — called with
                            the suggested filename, returns chosen path or None to cancel
    """
    def report(msg):
        if progress_callback:
            progress_callback(msg)
        else:
            print(msg)

    file_id = extract_file_id(url)
    if not file_id:
        report(f"\u274c Could not extract file ID from: {url}")
        return None

    view_url = f"https://drive.google.com/file/d/{file_id}/view"
    report(f"\U0001f4c4 File ID: {file_id}")
    report(f"\U0001f310 URL: {view_url}")

    # Setup Chrome
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    # Disable download prompts
    options.add_experimental_option(
        "prefs",
        {
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
        },
    )

    report("\U0001f680 Starting Chrome...")
    driver = webdriver.Chrome(options=options)
    driver.set_script_timeout(300)  # 5 min — long docs need time to scroll

    try:
        report("\U0001f310 Loading PDF preview...")
        driver.get(view_url)
        time.sleep(5)

        # Get title for filename
        title = driver.title.replace(" - Google Drive", "").strip() or "download"
        report(f"\U0001f4c4 Title: {title}")

        # Wait for PDF viewer
        report("\u23f3 Waiting for PDF viewer to load...")
        try:
            WebDriverWait(driver, 30).until(
                lambda d: d.execute_script(
                    "return !!document.querySelector("
                    "'.ndfHFb-c4YZDc-cYSp0e-s2gQvd.ndfHFb-c4YZDc-s2gQvd')"
                )
            )
        except Exception:
            report("\u274c PDF viewer did not load. The file may require login or be unavailable.")
            return None

        report("\u2705 PDF viewer loaded.")

        # Scroll through all pages to force rendering
        report("\U0001f4dc Scrolling to load all pages...")
        driver.execute_async_script(
            """
            const done = arguments[arguments.length - 1];
            (async function scrollAll() {
                const sc = document.querySelector(
                    '.ndfHFb-c4YZDc-cYSp0e-s2gQvd.ndfHFb-c4YZDc-s2gQvd'
                );
                const total = sc.scrollHeight;
                const step = sc.clientHeight;
                for (let p = 0; p <= total; p += step * 0.8) {
                    sc.scrollTop = p;
                    await new Promise(r => setTimeout(r, 400));
                }
                sc.scrollTop = 0;
                done();
            })();
            """
        )
        time.sleep(2)

        # Count loaded pages
        num_pages = driver.execute_script(
            "return document.querySelectorAll('img[src^=\"blob\"]').length;"
        )
        report(f"\u2705 {num_pages} pages loaded.")

        if num_pages == 0:
            report("\u274c No pages found. The file may require login.")
            return None

        # Capture each page as JPEG
        quality_js = jpeg_quality / 100
        report(
            f"\U0001f5bc\ufe0f  Capturing pages (scale={scale}, quality={jpeg_quality})..."
        )
        jpeg_buffers = []

        for i in range(num_pages):
            b64_data = driver.execute_script(
                f"""
                const img = document.querySelectorAll('img[src^="blob"]')[{i}];
                const w = Math.round(img.naturalWidth * {scale});
                const h = Math.round(img.naturalHeight * {scale});
                const c = document.createElement('canvas');
                c.width = w; c.height = h;
                const ctx = c.getContext('2d');
                ctx.imageSmoothingEnabled = true;
                ctx.imageSmoothingQuality = 'high';
                ctx.drawImage(img, 0, 0, w, h);
                return c.toDataURL('image/jpeg', {quality_js}).split(',')[1];
                """
            )

            jpeg_bytes = base64.b64decode(b64_data)

            dims = driver.execute_script(
                f"""
                const img = document.querySelectorAll('img[src^="blob"]')[{i}];
                return [
                    Math.round(img.naturalWidth * {scale}),
                    Math.round(img.naturalHeight * {scale})
                ];
                """
            )

            jpeg_buffers.append(
                {"data": jpeg_bytes, "width": dims[0], "height": dims[1]}
            )

            if (i + 1) % 10 == 0 or i == num_pages - 1:
                size_so_far = sum(len(b["data"]) for b in jpeg_buffers)
                report(
                    f"   {i + 1}/{num_pages} pages "
                    f"({size_so_far / 1024 / 1024:.1f} MB so far)"
                )

        # Build PDF
        report("\U0001f4dd Building PDF...")
        pdf_bytes = build_pdf(jpeg_buffers)

        # Save file
        if not output_path:
            safe_name = re.sub(r'[<>:"/\\|?*]', "_", title)
            filename = f"{safe_name}.pdf"
            if save_path_callback:
                output_path = save_path_callback(filename)
                if not output_path:
                    report("\u274c Save cancelled by user.")
                    return None
            else:
                output_path = filename

        with open(output_path, "wb") as f:
            f.write(pdf_bytes)

        size_mb = len(pdf_bytes) / 1024 / 1024
        report(f"\u2705 Saved: {output_path} ({size_mb:.2f} MB, {num_pages} pages)")
        return output_path

    finally:
        driver.quit()
        report("\U0001f6d1 Chrome closed.")


class Api:
    """pywebview JS API — methods are callable from the frontend."""

    def __init__(self):
        self._window = None

    def _save_as(self, suggested_name):
        """Show a native Save As dialog and return the chosen path or None."""
        webview = import_webview()
        result = self._window.create_file_dialog(
            webview.FileDialog.SAVE,
            save_filename=suggested_name,
            file_types=("PDF Files (*.pdf)",),
        )
        if result:
            path = result if isinstance(result, str) else result[0]
            return path
        return None

    def download(self, url, opts=None):
        import subprocess as _sp

        opts = opts or {}
        quality = int(opts.get("quality", 92))
        scale = float(opts.get("scale", 0.9))

        def _progress(msg):
            safe = json.dumps(msg)
            self._window.evaluate_js(f"updateProgress({safe})")

        try:
            path = download_drive_pdf(
                url,
                scale=scale,
                jpeg_quality=quality,
                progress_callback=_progress,
                save_path_callback=self._save_as,
            )
            if path:
                abs_path = os.path.abspath(path)
                # Open file explorer with the file selected
                if sys.platform == "win32":
                    _sp.Popen(["explorer", "/select,", abs_path])
                elif sys.platform == "darwin":
                    _sp.Popen(["open", "-R", abs_path])
                else:
                    _sp.Popen(["xdg-open", os.path.dirname(abs_path)])
                return {"success": True, "path": abs_path}
            return {"success": False, "error": "Download failed or cancelled."}
        except Exception as e:
            return {"success": False, "error": str(e)}


_webview_module = None


def import_webview():
    """Return the cached webview module."""
    return _webview_module


def gui_main():
    """Launch the pywebview desktop GUI."""
    global _webview_module
    import webview
    _webview_module = webview

    api = Api()
    window = webview.create_window(
        "Google Drive PDF Downloader",
        html=HTML_UI,
        js_api=api,
        width=700,
        height=520,
    )
    api._window = window
    webview.start()


def main():
    print("=" * 60)
    print("  Google Drive View-Only PDF Downloader")
    print("  (Python + Selenium)")
    print("=" * 60)
    print()

    url = input("\U0001f517 Enter Google Drive URL (or file ID): ").strip()
    if not url:
        print("\u274c No URL provided.")
        return

    output = input("\U0001f4be Output filename (Enter for auto): ").strip() or None

    scale_in = input("\U0001f4d0 Scale 0.5-1.0 (Enter for 0.9): ").strip()
    scale = float(scale_in) if scale_in else 0.9
    scale = max(0.5, min(1.0, scale))

    quality_in = input("\U0001f3a8 JPEG quality 1-100 (Enter for 92): ").strip()
    quality = int(quality_in) if quality_in else 92
    quality = max(1, min(100, quality))

    headless_in = input("\U0001f47b Headless mode? (Y/n): ").strip().lower()
    headless = headless_in != "n"

    print()
    result = download_drive_pdf(url, output, scale, quality, headless)

    if result:
        full_path = os.path.abspath(result)
        print()
        print(f"\U0001f389 Success! File saved to: {full_path}")
    else:
        print()
        print("\u274c Download failed.")


if __name__ == "__main__":
    if "--cli" in sys.argv:
        main()
    else:
        gui_main()
