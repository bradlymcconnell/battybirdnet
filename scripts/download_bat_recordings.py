#!/usr/bin/env python3
"""
Bat Recording Downloader & Time-Shift Processor
===============================================
Queries the BattyBirdNET-Pi station (battybird.local) for the top highest confidence
recordings of any requested bat species, automatically time-shifts (pitch-expands)
them into the human-audible frequency range (e.g. 0.1x speed / 48 kHz), and downloads
them to your local machine ready to play.

Runs seamlessly on macOS (via SSH/SCP) or locally on battybird itself.

Usage:
  python3 download_bat_recordings.py "Brazilian free-tailed bat"
  python3 download_bat_recordings.py seminole --count 3 --play
  python3 download_bat_recordings.py --list
  python3 download_bat_recordings.py hoary --spectrogram --open
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

DEFAULT_HOST = "battybird.local"
DEFAULT_USER = "birder"
DEFAULT_DB_PATH = "/home/birder/BirdNET-Pi/scripts/birds.db"
DEFAULT_AUDIO_ROOT = "/home/birder/BirdSongs/Extracted/By_Date"
DEFAULT_OUT_DIR = os.path.expanduser("~/Downloads/Bat_Recordings")


def is_local_station(db_path):
    """Detect whether script is running directly on the battybird station."""
    return os.path.exists(db_path)


def run_remote_cmd(host, user, cmd, capture_output=True, timeout=30):
    ssh_cmd = [
        "ssh",
        "-o", "ConnectTimeout=8",
        "-o", "BatchMode=yes",
        f"{user}@{host}",
        cmd
    ]
    try:
        res = subprocess.run(ssh_cmd, capture_output=capture_output, text=True, timeout=timeout)
        if res.returncode != 0 and capture_output:
            return None, res.stderr.strip()
        return res.stdout, None
    except subprocess.TimeoutExpired:
        return None, "SSH connection timed out"
    except Exception as e:
        return None, str(e)


def query_db(host, user, db_path, sql):
    if is_local_station(db_path):
        try:
            res = subprocess.run(["sqlite3", "-json", db_path, sql], capture_output=True, text=True)
            if res.returncode != 0:
                return None, res.stderr.strip()
            return res.stdout, None
        except Exception as e:
            return None, str(e)
    else:
        escaped_sql = sql.replace('"', '\\"')
        cmd = f"sqlite3 -json {db_path} \"{escaped_sql}\""
        return run_remote_cmd(host, user, cmd)


def sanitize_folder_name(name):
    clean = re.sub(r"[ ']", "_", name)
    clean = re.sub(r"[^A-Za-z0-9_-]", "", clean)
    return clean.strip("_")


def list_detected_species(host, user, db_path):
    sql = (
        "SELECT Sci_Name, Com_Name, COUNT(*) as Count, "
        "ROUND(MAX(Confidence)*100, 1) as Max_Conf, "
        "MIN(Date) as First_Seen, MAX(Date) as Last_Seen "
        "FROM detections "
        "GROUP BY Sci_Name, Com_Name "
        "ORDER BY Count DESC;"
    )
    out, err = query_db(host, user, db_path, sql)
    if not out:
        print(f"Error querying database: {err}", file=sys.stderr)
        return []
    try:
        return json.loads(out)
    except Exception as e:
        print(f"Failed to parse database output: {e}\nRaw output: {out}", file=sys.stderr)
        return []


def print_species_table(species_list):
    print("\n" + "=" * 78)
    print(" BAT SPECIES RECORDED ON BATTYBIRDNET-PI")
    print("=" * 78)
    print(f" {'Common Name':<30} {'Scientific Name':<25} {'Calls':<8} {'Top Conf':<8}")
    print("-" * 78)
    for sp in species_list:
        com = sp.get("Com_Name", "Unknown")
        sci = sp.get("Sci_Name", "")
        cnt = f"{sp.get('Count', 0):,}"
        conf = f"{sp.get('Max_Conf', 0)}%"
        print(f" {com:<30} {sci:<25} {cnt:<8} {conf:<8}")
    print("=" * 78 + "\n")


def match_species(query, available_species):
    q = query.lower().strip()
    exact = [sp for sp in available_species if q == sp['Com_Name'].lower() or q == sp['Sci_Name'].lower()]
    if exact:
        return exact[0]
    
    partial = [sp for sp in available_species if q in sp['Com_Name'].lower() or q in sp['Sci_Name'].lower()]
    if len(partial) == 1:
        return partial[0]
    elif len(partial) > 1:
        return partial
    return None


def fetch_top_recordings(host, user, db_path, sci_name, com_name, count=3, date_filter=None, min_conf=0.0):
    date_clause = ""
    if date_filter:
        if date_filter.lower() == "today":
            date_val = datetime.now().strftime("%Y-%m-%d")
        elif date_filter.lower() == "yesterday":
            from datetime import timedelta
            date_val = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        else:
            date_val = date_filter
        date_clause = f"AND Date = '{date_val}'"

    sql = (
        f"SELECT Date, Time, Sci_Name, Com_Name, MAX(Confidence) as Confidence, File_Name "
        f"FROM detections "
        f"WHERE (Sci_Name = '{sci_name}' OR Com_Name = '{com_name}') "
        f"{date_clause} "
        f"GROUP BY File_Name "
        f"HAVING Confidence >= {min_conf} "
        f"ORDER BY Confidence DESC "
        f"LIMIT {count};"
    )
    out, err = query_db(host, user, db_path, sql)
    if not out:
        print(f"Error querying top recordings: {err}", file=sys.stderr)
        return []
    try:
        return json.loads(out)
    except Exception as e:
        print(f"Failed to parse database output: {e}\nRaw output: {out}", file=sys.stderr)
        return []


def ensure_timeshift(host, user, db_path, orig_path, shifted_path, speed=0.1, rate=48000):
    if is_local_station(db_path):
        if os.path.exists(shifted_path):
            return True, "already exists"
        os.makedirs(os.path.dirname(shifted_path), exist_ok=True)
        res = subprocess.run(
            ["sox", orig_path, shifted_path, "speed", str(speed), "rate", str(rate)],
            capture_output=True, text=True
        )
        if res.returncode != 0:
            return False, res.stderr.strip()
        return True, "generated via sox"
    else:
        check_cmd = f"test -f {shifted_path} && echo EXISTS || echo MISSING"
        out, _ = run_remote_cmd(host, user, check_cmd)
        if out and "EXISTS" in out:
            return True, "already exists on station"

        shift_dir = os.path.dirname(shifted_path)
        build_cmd = (
            f"mkdir -p {shift_dir} 2>/dev/null || sudo mkdir -p {shift_dir}; "
            f"sudo chown -R {user}:{user} {shift_dir} 2>/dev/null; "
            f"sox {orig_path} {shifted_path} speed {speed} rate {rate}"
        )
        out, err = run_remote_cmd(host, user, build_cmd, timeout=45)
        if err and "FAIL" in err:
            return False, err
        return True, "generated via sox time-expansion"


def transfer_file(host, user, db_path, remote_path, local_path):
    if is_local_station(db_path):
        try:
            shutil.copy2(remote_path, local_path)
            return True
        except Exception as e:
            print(f"Local copy failed: {e}", file=sys.stderr)
            return False
    else:
        scp_cmd = [
            "scp",
            "-q",
            "-o", "ConnectTimeout=8",
            "-o", "BatchMode=yes",
            f"{user}@{host}:{remote_path}",
            local_path
        ]
        res = subprocess.run(scp_cmd)
        return res.returncode == 0


def main():
    parser = argparse.ArgumentParser(
        description="Download top-confidence bat recordings from BattyBirdNET-Pi, timeshifted for audible playback."
    )
    parser.add_argument("species", nargs="?", help="Common name or scientific name snippet (e.g. 'seminole', 'brazilian', 'yellow')")
    parser.add_argument("-l", "--list", action="store_true", help="List all bat species detected on the station and exit")
    parser.add_argument("-n", "--count", type=int, default=3, help="Number of distinct top recordings to download (default: 3)")
    parser.add_argument("-s", "--speed", type=float, default=0.1, help="Time-expansion speed factor (default: 0.1 = 10x slower)")
    parser.add_argument("-r", "--rate", type=int, default=48000, help="Output sample rate in Hz (default: 48000)")
    parser.add_argument("-o", "--output-dir", default=DEFAULT_OUT_DIR, help=f"Local download folder (default: {DEFAULT_OUT_DIR})")
    parser.add_argument("--date", help="Filter by date (YYYY-MM-DD, 'today', or 'yesterday')")
    parser.add_argument("--min-conf", type=float, default=0.0, help="Minimum confidence cutoff between 0.0 and 1.0")
    parser.add_argument("--spectrogram", action="store_true", help="Also download matching .png spectrogram images")
    parser.add_argument("--original", action="store_true", help="Also download original unshifted ultrasonic audio files")
    parser.add_argument("--play", action="store_true", help="Play the #1 highest confidence recording immediately on macOS")
    parser.add_argument("--open", action="store_true", help="Open the download destination folder in macOS Finder")
    parser.add_argument("--host", default=DEFAULT_HOST, help=f"Battybird IP/hostname (default: {DEFAULT_HOST})")
    parser.add_argument("--user", default=DEFAULT_USER, help=f"SSH username (default: {DEFAULT_USER})")

    args = parser.parse_args()

    local_mode = is_local_station(DEFAULT_DB_PATH)
    if local_mode:
        print("Running in local mode on battybird station.")
    else:
        print(f"Connecting to BattyBirdNET-Pi at {args.host}...")

    species_list = list_detected_species(args.host, args.user, DEFAULT_DB_PATH)
    if not species_list:
        print("Could not retrieve species list. Please verify network and SSH access to battybird.", file=sys.stderr)
        sys.exit(1)

    if args.list or not args.species:
        print_species_table(species_list)
        if not args.species:
            print("To download recordings, run:")
            print(f"  {sys.argv[0]} \"<Species Name>\" [--play] [--spectrogram]")
            print(f"Example: {sys.argv[0]} seminole --play\n")
        sys.exit(0)

    matched = match_species(args.species, species_list)
    if not matched:
        print(f"No detected bat species matching '{args.species}'.", file=sys.stderr)
        print_species_table(species_list)
        sys.exit(1)
    elif isinstance(matched, list):
        print(f"\nMultiple species matched '{args.species}':")
        for idx, sp in enumerate(matched, 1):
            print(f"  [{idx}] {sp['Com_Name']} ({sp['Sci_Name']}) - {sp['Count']:,} calls")
        print("\nPlease re-run specifying one of the exact names above.\n")
        sys.exit(1)

    target_species = matched
    com_name = target_species["Com_Name"]
    sci_name = target_species["Sci_Name"]
    total_calls = target_species.get("Count", 0)
    print(f"\nTarget Species: {com_name} ({sci_name}) [Total Station Calls: {total_calls:,}]")

    recordings = fetch_top_recordings(
        args.host, args.user, DEFAULT_DB_PATH,
        sci_name, com_name,
        count=args.count,
        date_filter=args.date,
        min_conf=args.min_conf
    )

    if not recordings:
        print(f"No recordings found for {com_name} with current filters.", file=sys.stderr)
        sys.exit(1)

    out_dir = Path(os.path.expanduser(args.output_dir)) / sanitize_folder_name(com_name)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"\nFound top {len(recordings)} distinct recordings:")
    print("-" * 78)

    downloaded_shifted_files = []

    for rank, rec in enumerate(recordings, 1):
        date_str = rec["Date"]
        time_str = rec["Time"]
        clean_time = time_str.replace(":", "")
        conf_pct = round(rec["Confidence"] * 100, 1)
        orig_fn = rec["File_Name"]
        
        com_dir = re.sub(r"[ ']", "_", com_name)
        orig_remote = f"{DEFAULT_AUDIO_ROOT}/{date_str}/{com_dir}/{orig_fn}"
        
        # Timeshifted path on remote
        if args.speed == 0.1:
            shifted_remote = f"{DEFAULT_AUDIO_ROOT}/batshifted/{date_str}/{com_dir}/{orig_fn}"
        else:
            speed_slug = str(args.speed).replace(".", "_")
            shifted_remote = f"{DEFAULT_AUDIO_ROOT}/batshifted_{speed_slug}/{date_str}/{com_dir}/{orig_fn}"

        print(f"[{rank}] {date_str} {time_str} | Confidence: {conf_pct}% | File: {orig_fn}")

        # Ensure timeshifted file is prepared on battybird
        ok, msg = ensure_timeshift(
            args.host, args.user, DEFAULT_DB_PATH,
            orig_remote, shifted_remote,
            speed=args.speed, rate=args.rate
        )
        if not ok:
            print(f"    Failed timeshifting audio: {msg}", file=sys.stderr)
            continue

        base_clean = f"{rank:02d}_{sanitize_folder_name(com_name)}_{date_str}_{clean_time}_conf{conf_pct}pct"
        local_shifted_fn = f"{base_clean}_slow{args.speed}x.wav"
        local_shifted_path = out_dir / local_shifted_fn

        # Download timeshifted file
        if transfer_file(args.host, args.user, DEFAULT_DB_PATH, shifted_remote, str(local_shifted_path)):
            sz_mb = local_shifted_path.stat().st_size / (1024 * 1024)
            print(f"    Downloaded Audible Playback: {local_shifted_fn} ({sz_mb:.2f} MB)")
            downloaded_shifted_files.append(local_shifted_path)
        else:
            print(f"    Failed downloading {local_shifted_fn}", file=sys.stderr)

        # Optional: Spectrogram PNG
        if args.spectrogram:
            spec_remote = f"{orig_remote}.png"
            local_spec_path = out_dir / f"{base_clean}_spectrogram.png"
            if transfer_file(args.host, args.user, DEFAULT_DB_PATH, spec_remote, str(local_spec_path)):
                print(f"    Downloaded Spectrogram: {local_spec_path.name}")

        # Optional: Original Ultrasonic WAV
        if args.original:
            local_orig_path = out_dir / f"{base_clean}_original_ultrasonic.wav"
            if transfer_file(args.host, args.user, DEFAULT_DB_PATH, orig_remote, str(local_orig_path)):
                print(f"    Downloaded Raw Ultrasonic: {local_orig_path.name}")

    print("-" * 78)
    print(f"\nAll files saved to: {out_dir}")

    # Optional: Open Finder
    if args.open:
        subprocess.run(["open", str(out_dir)])

    # Optional: Play #1 highest confidence recording
    if args.play and downloaded_shifted_files:
        top_audio = downloaded_shifted_files[0]
        print(f"\nPlaying #{1} highest-confidence recording: {top_audio.name} ...")
        try:
            subprocess.run(["afplay", str(top_audio)])
        except Exception as e:
            print(f"Playback failed: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
