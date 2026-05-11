#!/usr/bin/env python3
"""
📡  find_camera.py — discover your WiFi CCTV camera's RTSP URL
================================================================
Scans your local network for devices on common CCTV ports and
tests popular RTSP URL patterns automatically.

Usage:
  python find_camera.py
  python find_camera.py --ip 192.168.1.100          # test a specific IP
  python find_camera.py --user admin --pass mypass   # custom credentials
"""

import socket
import subprocess
import sys
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed


# Common RTSP URL templates for popular camera brands
RTSP_TEMPLATES = [
    "rtsp://{user}:{pwd}@{ip}:{port}/stream1",
    "rtsp://{user}:{pwd}@{ip}:{port}/stream2",
    "rtsp://{user}:{pwd}@{ip}:{port}/live",
    "rtsp://{user}:{pwd}@{ip}:{port}/live/ch00_0",
    "rtsp://{user}:{pwd}@{ip}:{port}/live/main",
    "rtsp://{user}:{pwd}@{ip}:{port}/h264Preview_01_main",    # Reolink
    "rtsp://{user}:{pwd}@{ip}:{port}/cam/realmonitor?channel=1&subtype=0",  # Dahua
    "rtsp://{user}:{pwd}@{ip}:{port}/Streaming/Channels/101",  # Hikvision
    "rtsp://{user}:{pwd}@{ip}:{port}/video1",
    "rtsp://{user}:{pwd}@{ip}:{port}/mpeg4/media.amp",
    "rtsp://{ip}:{port}/stream1",    # no auth
    "rtsp://{ip}:{port}/live",       # no auth
]

RTSP_PORTS = [554, 8554, 1935]


def get_local_subnet() -> str:
    """Return the local subnet prefix, e.g. '192.168.1'."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        return ".".join(ip.split(".")[:3])
    except Exception:
        return "192.168.1"
    finally:
        s.close()


def port_open(ip: str, port: int, timeout: float = 0.5) -> bool:
    """Return True if the TCP port is open."""
    try:
        with socket.create_connection((ip, port), timeout=timeout):
            return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False


def scan_network(subnet: str) -> list[str]:
    """Scan subnet for devices with open RTSP ports. Returns list of IPs."""
    print(f"\n🔍  Scanning {subnet}.1–254 for RTSP ports {RTSP_PORTS} …")
    hits = []

    def check(i):
        ip = f"{subnet}.{i}"
        for port in RTSP_PORTS:
            if port_open(ip, port):
                return ip
        return None

    with ThreadPoolExecutor(max_workers=60) as ex:
        futs = {ex.submit(check, i): i for i in range(1, 255)}
        for fut in as_completed(futs):
            result = fut.result()
            if result:
                hits.append(result)
                print(f"  📷  Found device at {result}")

    return hits


def try_rtsp_url(url: str) -> bool:
    """Return True if OpenCV can open the RTSP URL and grab a frame."""
    try:
        import cv2
        cap = cv2.VideoCapture(url, cv2.CAP_FFMPEG)
        cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 4000)
        cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 4000)
        if cap.isOpened():
            ret, _ = cap.read()
            cap.release()
            return ret
        return False
    except Exception:
        return False


def find_rtsp(ip: str, user: str, pwd: str) -> list[str]:
    """Try all RTSP templates for an IP. Returns list of working URLs."""
    working = []
    for port in RTSP_PORTS:
        if not port_open(ip, port):
            continue
        print(f"\n  Testing {ip}:{port} …")
        for tmpl in RTSP_TEMPLATES:
            url = tmpl.format(ip=ip, port=port, user=user, pwd=pwd)
            sys.stdout.write(f"    {url} … ")
            sys.stdout.flush()
            ok = try_rtsp_url(url)
            print("✅ WORKS!" if ok else "✗")
            if ok:
                working.append(url)
    return working


def main():
    parser = argparse.ArgumentParser(description="Find your CCTV camera's RTSP URL")
    parser.add_argument("--ip", help="Skip scan — test a specific camera IP")
    parser.add_argument("--user", "-u", default="admin", help="Camera username (default: admin)")
    parser.add_argument("--password", "--pass", "-p", default="", help="Camera password (default: empty)")
    args = parser.parse_args()

    print("=" * 60)
    print("  📡  CCTV Camera RTSP Finder")
    print("=" * 60)

    if args.ip:
        ips = [args.ip]
    else:
        subnet = get_local_subnet()
        print(f"\n  Your local subnet: {subnet}.x")
        ips = scan_network(subnet)

    if not ips:
        print("\n⚠️  No devices found with open RTSP ports.")
        print("   Tips:")
        print("   • Make sure your camera is on and connected to WiFi")
        print("   • Try specifying the IP manually: python find_camera.py --ip <camera-ip>")
        print("   • Check your camera's app for the IP address")
        return

    print(f"\n\n🎯  Testing RTSP URLs on {len(ips)} device(s)…")
    all_working = {}
    for ip in ips:
        urls = find_rtsp(ip, args.user, args.password)
        if urls:
            all_working[ip] = urls

    print("\n" + "=" * 60)
    if all_working:
        print("✅  WORKING RTSP URLs FOUND:\n")
        for ip, urls in all_working.items():
            for url in urls:
                print(f"    {url}")
        print("\n👉  Copy one of the above URLs and run:")
        first_url = list(all_working.values())[0][0]
        print(f'    python people_counter.py "{first_url}"')
    else:
        print("⚠️  No working RTSP streams found. Possible reasons:")
        print("   • Wrong username/password — try: --user admin --password yourpassword")
        print("   • Camera uses a non-standard URL — check the camera's manual or app")
        print("   • Camera brand-specific tips:")
        print("     Reolink  → use the Reolink app to find IP, then try port 554")
        print("     Hikvision → rtsp://user:pass@ip:554/Streaming/Channels/101")
        print("     Dahua     → rtsp://user:pass@ip:554/cam/realmonitor?channel=1&subtype=0")
        print("     TP-Link   → rtsp://user:pass@ip:554/stream1")
    print("=" * 60)


if __name__ == "__main__":
    main()
