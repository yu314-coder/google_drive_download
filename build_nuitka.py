#!/usr/bin/env python3
"""Build a standalone executable using Nuitka."""

import subprocess
import sys


def main():
    cmd = [
        sys.executable, "-m", "nuitka",
        "--standalone",
        "--onefile",
        "--output-dir=dist",
        "--output-filename=GDrivePDFDownloader",
        # pywebview plugin handles webview imports automatically
        "--include-package=selenium",
        # Windows-specific
        "--windows-console-mode=disable",
        "--windows-icon-from-ico=DriveDownloader.ico",
        "drive_pdf_downloader.py",
    ]

    print("Running:", " ".join(cmd))
    subprocess.run(cmd, check=True)
    print("\nBuild complete! Check the dist/ folder.")


if __name__ == "__main__":
    main()
