# BattyBirdNET-Pi System Architecture & Hardware

This document details the hardware specifications, audio subsystem engineering, and networking topology that powers **BattyBirdNET-Pi** and its connection to the **BirdFrame** e-ink display.

---

## 1. System Topology & Network Map

```mermaid
graph TD
    subgraph LAN["Local Area Network (Local LAN)"]
        BattyPi["battybird (battybird.local)\nRaspberry Pi 5 (4GB)\nAudioMoth USB Mic (256 kHz)\nBattyBirdNET-Pi Core (Port 80)"]
        BirdPi["birdnetpi (birdnetpi.local)\nRaspberry Pi 4 (4GB)\nAudible USB Mic (48 kHz)\nBirdNET-Pi Core (Port 80)"]
        FramePi["birdframe (birdframe.local)\nRaspberry Pi 4\n13.3-inch Inky Impression E-Ink\nbirdframe-api daemon (Port 8088)"]
        HAServer["Home Assistant (homeassistant.local:8123)\nVirtual Switches & Automation Bus"]
    end

    subgraph AudioEngine["Audio Pipeline on battybird"]
        AudioMoth["AudioMoth v1.2 Mic\n(ID 16d0:06f3)\n256 kHz Sampling"] --> ALSA["ALSA Sound Subsystem\nhw:BatMic,0"]
        ALSA --> RingBuffer["arecord / ffmpeg Ringbuffer\n(15s WAV chunks)"]
        RingBuffer --> Classifier["BattyBirdNET-Analyzer\nUSA-EAST TFLite (256 kHz)"]
        Classifier --> SQLite["SQLite Database\n/home/birder/BirdNET-Pi/scripts/birds.db"]
    end

    subgraph DisplayPipeline["Display Cycle on birdframe"]
        Timer["Cron / Event Loop"] --> NodeCheck{"Active Node Mode?"}
        NodeCheck -->|Day / 08:30| FetchBirds["GET http://birdnetpi.local/avian/api/...\nhours=today"]
        NodeCheck -->|Night / 17:00| FetchBats["GET http://battybird.local/avian/api/...\nhours=dusk-to-dawn"]
        FetchBats --> LayoutEngine["display.py Layout Engine\n(Cartoon / Vintage / Gothic)"]
        LayoutEngine --> ScreenUpdate["Electrophoretic Dither & Flash"]
    end

    BattyPi <-->|Direct LAN REST| FramePi
    BirdPi <-->|Direct LAN REST| FramePi
    HAServer <-->|REST / WebSocket| FramePi
```

---

## 2. Hardware Specifications & Procurement Bill of Materials (BOM)

### Procurement & Invoice Details
* **Vendor**: [LABmaker](https://www.labmaker.org/) (a division of Phenosys GmbH, Berlin, Germany)
* **Order Date**: October 3, 2026
* **Deployment Date**: October 15, 2026
* **Bill of Materials**:
  | Item Description | SKU | HS Code | Unit Price | Qty | Total |
  | :--- | :--- | :--- | :--- | :--- | :--- |
  | **AudioMoth USB Microphone** | `H250` | `851989` | $79.00 | 1 | $79.00 |
  | **AudioMoth USB Microphone Case (Green)** | `H260` | `392310` | $29.99 | 1 | $29.99 |
  | **International Express Shipping** | — | — | $39.00 | 1 | $39.00 |
  | **Total Procurement Cost** | | | | | **$147.99 USD** |

### Ultrasonic Microphone: AudioMoth v1.2
* **Hardware Model**: AudioMoth USB Microphone (SKU `H250`) in Weatherproof Acoustic Case (SKU `H260`)
* **USB Identification**: `ID 16d0:06f3 MCS 384kHz AudioMoth USB Microphone`
* **Sampling Rate**: Configured at **256 kHz** ($256,000\text{ samples/sec}$), capable of capturing ultrasonic bat echolocation frequencies up to **128 kHz Nyquist limit**.
* **Acoustic Enclosure**: Acoustic-permeable weatherproof housing.

### Host Machine: Raspberry Pi 5 (4GB)
* **Processor**: Broadcom BCM2712 quad-core Arm Cortex-A76 at 2.4 GHz.
* **Operating System**: Raspberry Pi OS Lite 64-bit (Debian 12 Bookworm, kernel 6.18+).
* **RAM Utilization**: Peak memory usage remains under **1.9 GB** (~45% utilization), providing substantial headroom for real-time 256 kHz ringbuffer recording and TFLite neural inference.

---

## 3. Persistent ALSA Audio Subsystem

To ensure the AudioMoth microphone remains bound to a deterministic ALSA card identifier across USB reconnects and kernel updates, a udev rule is installed in `/etc/udev/rules.d/99-acoustic-mics.rules`:

```udev
SUBSYSTEM=="sound", ATTRS{idVendor}=="16d0", ATTRS{idProduct}=="06f3", ATTR{id}="BatMic"
```

In `/home/birder/BirdNET-Pi/birdnet.conf`:
```bash
REC_CARD="hw:BatMic,0"
SAMPLING_RATE=256000
BAT_SAMPLING_RATE=256000
BAT_HIGHPASS_FREQ=10000
```

---

## 4. Local LAN Priority & Direct SSH Routing

To eliminate latency and bypass external mesh loops during internal operations, `~/.ssh/config` enforces direct local LAN connections across all monitoring nodes:

```sshconfig
Host birdframe
    HostName birdframe.local
    User birder
    StrictHostKeyChecking no

Host battybird
    HostName battybird.local
    User birder
    StrictHostKeyChecking no

Host birdnetpi
    HostName birdnetpi.local
    User birder
    StrictHostKeyChecking no
```

For offsite or remote monitoring stations (e.g. cabin, lakehouse), **Tailscale** provides private mesh connectivity with zero firewall reconfiguration or port forwarding.
