# Google Drive View-Only PDF Downloader

Download PDFs from Google Drive even when the owner has disabled downloading. Works with any publicly viewable (or shared-with-you) file.

## How It Works

1. Opens the Google Drive PDF preview in a headless Chrome browser
2. Scrolls through every page to force the viewer to render them
3. Captures each rendered page as a high-quality JPEG via HTML5 Canvas
4. Assembles a valid PDF from scratch — no external PDF library needed
5. Prompts you to choose where to save, then opens the file in Explorer

## Methods

### Desktop App (GUI)

A native window with a URL field, quality/scale options, and a Save As dialog.

**Requirements:** Python 3.10+, Chrome/Chromium installed

```bash
pip install selenium pywebview
python drive_pdf_downloader.py
```

1. Paste the Google Drive link
2. Pick quality and scale (or keep the defaults)
3. Click **Download**
4. A **Save As** dialog appears once the pages are captured — choose where to save
5. Explorer opens with the file selected

### Command Line (CLI)

```bash
pip install selenium
python drive_pdf_downloader.py --cli
```

You'll be prompted for URL, output filename, scale, JPEG quality, and headless mode.

### Browser Console (JavaScript)

No Python required — runs directly in Chrome DevTools.

1. Open the Google Drive PDF in Chrome
2. Press **F12** → Console tab
3. Paste the contents of `gdrive_pdf_download.js` and press Enter
4. The PDF downloads automatically

## Configuration

| Parameter    | Default | Range   | Description                          |
|--------------|---------|---------|--------------------------------------|
| Scale        | 0.9     | 0.5–1.0 | Image scale factor. 0.9 ≈ 170 DPI  |
| JPEG Quality | 92      | 1–100   | 92 = visually lossless, 60 = small  |

## Building a Standalone Executable

Compile into a single `.exe` with [Nuitka](https://nuitka.net):

```bash
pip install nuitka
python build_nuitka.py
```

The output goes to `dist/GDrivePDFDownloader.exe` — no Python installation needed on the target machine. The app icon (`DriveDownloader.ico`) is embedded automatically.

## Project Structure

```
drive_pdf_downloader.py   # Main script (GUI + CLI + core logic)
gdrive_pdf_download.js    # Standalone browser-console version
build_nuitka.py           # Nuitka build script
DriveDownloader.ico       # App icon
```

## Notes

- Works with view-only files where download is disabled by the owner
- Full color output, no grayscale conversion
- The file must be accessible to you (public or shared with your account)
- Chrome or Chromium must be installed (Selenium uses it via ChromeDriver)
