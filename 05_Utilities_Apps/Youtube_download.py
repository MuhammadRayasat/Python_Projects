"""
╔══════════════════════════════════════╗
║        YouTube Video Downloader      ║
║         Powered by yt-dlp            ║
╚══════════════════════════════════════╝
Usage:
  python Youtube_download.py
  Then paste your YouTube URL when prompted.
"""

import subprocess
import sys
import os

# ── Auto-install yt-dlp if missing ──────────────────────────────────────────
def install(package):
    subprocess.check_call([sys.executable, "-m", "pip", "install", package, "-q"])

try:
    import yt_dlp
except ImportError:
    print("Installing yt-dlp...")
    install("yt-dlp")
    import yt_dlp

# ── Colors (ANSI) ────────────────────────────────────────────────────────────
RED    = "\033[91m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def banner():
    print(f"""
{CYAN}{BOLD}==========================================
      YouTube Video Downloader
         Powered by yt-dlp
=========================================={RESET}
""")

def choose_quality():
    print(f"{YELLOW}Select download quality:{RESET}")
    options = {
        "1": ("Best quality (single file)", "best"),
        "2": ("1080p", "best[height<=1080]"),
        "3": ("720p", "best[height<=720]"),
        "4": ("480p", "best[height<=480]"),
        "5": ("Audio only (MP3)", "bestaudio/best"),
    }
    for k, (label, _) in options.items():
        print(f"  {CYAN}[{k}]{RESET} {label}")

    choice = input(f"\n{BOLD}Enter choice [1-5] (default 1): {RESET}").strip() or "1"
    if choice not in options:
        print(f"{RED}Invalid choice, using best quality.{RESET}")
        choice = "1"

    return options[choice]

def choose_output_folder():
    default = r"D:\Downloads"
    folder = input(f"\n{BOLD}Save to folder [{default}]: {RESET}").strip()
    if not folder:
        folder = default
    os.makedirs(folder, exist_ok=True)
    return folder

def progress_hook(d):
    if d["status"] == "downloading":
        percent   = d.get("_percent_str", "?%").strip()
        speed     = d.get("_speed_str", "?").strip()
        eta       = d.get("_eta_str", "?").strip()
        filename  = os.path.basename(d.get("filename", ""))[:40]
        print(f"\r  {GREEN}Downloading {percent}{RESET}  Speed: {CYAN}{speed}{RESET}  ETA: {YELLOW}{eta}{RESET}  {filename[:30]}   ", end="", flush=True)
    elif d["status"] == "finished":
        print(f"\n  {GREEN}Download complete! Processing...{RESET}")

def download(url, format_str, label, output_folder):
    print(f"\n{BOLD}Fetching info...{RESET}")

    is_audio = "Audio only" in label

    # FFmpeg path
    ffmpeg_path = r"C:\Users\Lenovo\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg.Essentials_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1-essentials_build\bin"

    ydl_opts = {
        "format":           format_str,
        "outtmpl":          os.path.join(output_folder, "%(title).200B.%(ext)s"),
        "progress_hooks":   [progress_hook],
        "noplaylist":       True,
        "quiet":            True,
        "no_warnings":      True,
        "restrictfilenames": True,
        "ffmpeg_location":  ffmpeg_path,
    }

    # Only set merge format if not audio-only
    if not is_audio:
        ydl_opts["format"] = format_str + "/best"  # fallback to best if format not available

    if is_audio:
        ydl_opts["postprocessors"] = [{
            "key":            "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]
        ydl_opts.pop("merge_output_format", None)

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            title    = info.get("title", "Unknown")
            duration = info.get("duration", 0)
            mins, secs = divmod(duration, 60)

            print(f"\n  {BOLD}Title   :{RESET} {CYAN}{title}{RESET}")
            print(f"  {BOLD}Duration:{RESET} {mins}m {secs}s")
            print(f"  {BOLD}Quality :{RESET} {label}")
            print(f"  {BOLD}Save to :{RESET} {output_folder}\n")

            confirm = input(f"{BOLD}Start download? [Y/n]: {RESET}").strip().lower()
            if confirm in ("n", "no"):
                print(f"{YELLOW}Download cancelled.{RESET}")
                return

            print()
            ydl.download([url])

        print(f"\n{GREEN}{BOLD}Saved to: {output_folder}{RESET}\n")

    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e)
        if "ffmpeg" in error_msg.lower():
            print(f"\n{RED}FFmpeg is not installed or not in PATH.{RESET}")
            print(f"{YELLOW}Trying to download without merging (single format)...{RESET}\n")
            # Retry with simpler format that doesn't need ffmpeg
            ydl_opts["format"] = "best"
            ydl_opts.pop("merge_output_format", None)
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
                print(f"\n{GREEN}{BOLD}Saved to: {output_folder}{RESET}\n")
            except Exception as retry_error:
                print(f"\n{RED}Download failed: {retry_error}{RESET}")
        else:
            print(f"\n{RED}Download failed: {e}{RESET}")
    except Exception as e:
        print(f"\n{RED}Unexpected error: {e}{RESET}")

def main():
    banner()

    url = input(f"{BOLD}Paste YouTube URL: {RESET}").strip()
    if not url:
        print(f"{RED}No URL provided. Exiting.{RESET}")
        sys.exit(1)

    label, format_str = choose_quality()
    output_folder     = choose_output_folder()

    download(url, format_str, label, output_folder)

    try:
        again = input(f"\n{BOLD}Download another video? [y/N]: {RESET}").strip().lower()
    except EOFError:
        again = "n"

    if again in ("y", "yes"):
        main()
    else:
        print(f"\n{CYAN}Thanks for using YouTube Downloader! Goodbye{RESET}\n")

if __name__ == "__main__":
    main()