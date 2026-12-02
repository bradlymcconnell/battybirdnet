# BattyBirdNET-Pi & BirdFrame Nocturnal Ecosystem

> **Engineering guide, acoustic specifications, and display firmware documentation for autonomous ultrasonic bat detection and e-ink frame presentation.**

[![Platform](https://img.shields.io/badge/Platform-Raspberry%20Pi%205%20%7C%20Pi%204-red.svg)](https://www.raspberrypi.com/)
[![Sample Rate](https://img.shields.io/badge/Acoustic%20Sampling-256%20kHz%20Ultrasonic-blue.svg)](https://www.labmaker.org/products/audiomoth-usb-microphone)
[![Model](https://img.shields.io/badge/Classifier-USA--EAST%20Bat%20TFLite-green.svg)](https://github.com/rdz-oss/BattyBirdNET-Analyzer)
[![Display](https://img.shields.io/badge/E--Ink%20Display-Inky%20Impression%2013.3%22-purple.svg)](https://shop.pimoroni.com/products/inky-impression-13-3)
[![Smart Home](https://img.shields.io/badge/Integration-Home%20Assistant%20%7C%20Apple%20Home-orange.svg)](https://www.home-assistant.io/)

---

## 1. Overview & System Mission

The **BattyBirdNET-Pi** ecosystem extends standard diurnal acoustic wildlife monitoring into the nocturnal ultrasonic domain. While traditional BirdNET-Pi stations classify audible bird songs ($0\text{–}24\text{ kHz}$ at $48\text{ kHz}$ sampling), **BattyBirdNET-Pi** monitors echolocating bats ($15\text{–}128\text{ kHz}$ at $256\text{ kHz}$ sampling).

Detections are presented in real time on a wall-mounted **13.3-inch Inky Impression 7-color e-ink frame** (`birdframe`), which automatically transitions from **Avian Visitors** (daytime birds) to **Gothic Visitors** (nighttime bats).

```mermaid
flowchart TD
    subgraph Diurnal["Diurnal Acoustic Station - birdnetpi (birdnetpi.local)"]
        Mic1["Audible USB Mic (48 kHz)"] --> Engine1["BirdNET-Pi Engine (Port 80)"]
    end

    subgraph Nocturnal["Nocturnal Acoustic Station - battybird (battybird.local)"]
        Mic2["AudioMoth USB Mic (256 kHz)"] --> Engine2["BattyBirdNET-Pi Core (Port 80)"]
        Engine2 --> Classifier["BattyBirdNET-Analyzer (USA-EAST)"]
    end

    subgraph Display["13.3-Inch E-Ink Frame - birdframe (birdframe.local)"]
        Clock["Automated Day/Night Logic"] --> Switch{"Time Threshold?"}
        Switch -->|Day: 08:30 to 17:00| DayMode["Query birdnetpi (Birds)\nStyle: sketch | cartoon | vintage\nHours: today (00:00 to now)"]
        Switch -->|Night: 17:00 to 08:30| NightMode["Query battybird (Bats)\nStyle: cartoon | vintage | sketch\nHours: dusk-to-dawn (17:00 fixed anchor)"]
        DayMode --> LayoutEngine["Responsive Layout & Dithering Engine"]
        NightMode --> LayoutEngine
        LayoutEngine --> InkyScreen["Inky Impression 13.3-inch (1200 x 1600 Portrait)"]
    end

    subgraph SmartHome["Smart Home Control (homeassistant.local:8123)"]
        HA["Home Assistant Dashboard"] <--> Daemon["birdframe-api daemon (Port 8088)"]
        AppleHome["Apple Home (Room: 'Bird Frame')"] <--> HA
    end

    Engine1 -.->|REST API: Daytime| DayMode
    Engine2 -.->|REST API: Nighttime| NightMode
    Daemon -.->|Bi-Directional State Sync| Display
```

---

## 2. Key Architectural Features

### 🦇 Ultrasonic Audio Capture & High-Rate Sampling
- **Hardware**: LabMaker AudioMoth v1.2 USB Microphone (`ID 16d0:06f3`).
- **Acoustic Subsystem**: Full-spectrum recording at **256,000 samples/second** ($256\text{ kHz}$), providing up to $128\text{ kHz}$ Nyquist frequency.
- **ALSA Stability**: Persistent udev binding to `hw:BatMic,0` via `/etc/udev/rules.d/99-acoustic-mics.rules`.
- **Rumble Filtering**: 10 kHz software high-pass filter eliminates wind, HVAC, and road noise.

### 🧠 BattyBirdNET-Analyzer Machine Learning
- **Model**: `BattyBirdNET-USA-EAST-256kHz.tflite` (TensorFlow Lite neural classifier optimized for eastern North American chiropterans).
- **Classification Window**: 1.125-second sliding spectrogram segments evaluated against regional species label embeddings.
- **Autonomous DB Pipeline**: High-confidence detections recorded to SQLite database (`/home/birder/BirdNET-Pi/scripts/birds.db`).

### 🌙 Cumulative Dusk-to-Dawn Nocturnal Time Window
Standard monitoring resets at midnight (`00:00`), destroying evening bat counts right in the middle of peak foraging.
- **Fixed Lower Bound**: Queries anchor strictly to **17:00:00 (5:00 PM)**.
- **Cross-Midnight Continuity**: Detections from before midnight and after midnight accumulate seamlessly without vanishing.
- **Morning Coffee Window**: The completed night's roster remains displayed through breakfast and morning coffee until **8:30 AM**, when the frame transitions to daytime birds.
- *Detailed technical guide: [docs/nocturnal-window.md](docs/nocturnal-window.md)*

### 🎨 Tri-Mode Nocturnal Aesthetics
The frame firmware supports three visual interpretations for bat detections:
1. **Cartoon Cave Bats (`bats:cartoon`)**: Whimsical storybook bats roosting from stalactites in a deep limestone cavern with carved wood plaques.
2. **Vintage Audubon Folio (`bats:vintage`)**: 19th-century naturalist color folio plates with "Gothic Visitors" header and 5-species multi-panel layout.
3. **Gothic Specimen Etching (`bats:sketch`)**: Victorian copperplate etching with thorny bramble border, celestial moon phase medallion, and dual-show roosting + flight presentation.
- *Detailed technical guide: [docs/art-styles-and-assets.md](docs/art-styles-and-assets.md)*

### 📐 100% Audited Biological Asset Library
- **Anatomical Correctness**: 45 assets across 15 species audited to guarantee bats hang **claws at the top** with **heads and ears hanging downwards**.
- **Multi-Species Scaling**: Responsive layout geometry supporting 1 to 5 concurrent species.

### 🏠 Home Assistant & Apple Home Integration
- **Two-Way Daemon**: `birdframe-api.service` on port `8088` synchronizes node selections, style preferences, and manual hardware refreshes.
- **Apple Home**: All controls surfaced as virtual switches organized into the dedicated **"Bird Frame"** room.
- *Detailed technical guide: [docs/home-assistant-apple-home.md](docs/home-assistant-apple-home.md)*

### 🎧 Audible Ultrasonic Playback Tool
- **Script**: [`scripts/download_bat_recordings.py`](scripts/download_bat_recordings.py) automatically time-expands ultrasonic calls ($0.1\times$ speed) and resamples them to $48\text{ kHz}$ PCM audio, allowing human ears to hear bat echolocation pulses clearly.

---

## 3. Station Hardware, Sizing & Procurement Bill of Materials

### Hardware Comparison Matrix
| Metric | Diurnal Station (`birdnetpi`) | Nocturnal Station (`battybird`) | Display Frame (`birdframe`) |
| :--- | :--- | :--- | :--- |
| **IP Address** | `birdnetpi.local` | `battybird.local` | `birdframe.local` |
| **Hardware** | Raspberry Pi 4 (4GB) | Raspberry Pi 5 (4GB) | Raspberry Pi 4 (2GB) |
| **Microphone** | Standard 48 kHz USB Mic | AudioMoth v1.2 (256 kHz) | N/A |
| **Sampling Rate** | 48,000 Hz | 256,000 Hz | N/A |
| **Frequency Range**| 0 – 24 kHz | 10 – 128 kHz | N/A |
| **Active Model** | BirdNET 6K Global | USA-EAST 256kHz Bat | N/A |
| **Primary Hours** | 08:30 – 17:00 (`today`) | 17:00 – 08:30 (`dusk-to-dawn`) | Dynamic 24/7 Schedule |
| **Display Panel** | N/A | N/A | 13.3" Inky Impression (1200 × 1600) |

### Ultrasonic Hardware Procurement Bill of Materials (BOM)
* **Vendor**: [LABmaker](https://www.labmaker.org/) (Phenosys GmbH, Berlin, Germany)
* **Items**:
  - **AudioMoth USB Microphone** (SKU `H250`, HS Code `851989`): $79.00
  - **AudioMoth USB Microphone Case - Green** (SKU `H260`, HS Code `392310`): $29.99
  - **International Express Shipping**: $39.00
  - **Total Procurement**: **$147.99 USD** (Paid)

---

## 4. Modifications to `birdnetpi-frame`

All modifications implemented in the [`birdnetpi-frame`](https://github.com/bradlymcconnell/birdnetpi-frame) firmware are documented in detail in [docs/frame-modifications.md](docs/frame-modifications.md):

1. **`patched_source/display.py`**:
   - `load_config()`: Added automatic day/night time threshold evaluation (`auto_day_start = "08:30"`, `auto_night_start = "17:00"`) and station-specific style memory (`bird_style`, `bat_style`).
   - `fetch_recent()`: Added `dusk-to-dawn` timestamp synthesis (`since=YYYY-MM-DD 17:00:00`).
   - `render_cartoon_cave_bats()`: Implemented limestone cavern renderer with stalactite coordinates for up to 5 concurrent species.
   - `render_vintage_audubon_bats()`: Added 1800s naturalist color plate renderer with "Gothic Visitors" header and 2-top / 3-bottom responsive grid.
   - `render_naturalist_specimen_plate()`: Added Victorian etching renderer with hand-drawn thorny border, real-time moon phase medallion, and dual-show roost + flight presentation.
2. **`avian/api/birdnet-api.php`**:
   - Added support for `hours=dusk-to-dawn` and `since=YYYY-MM-DD HH:MM:SS` query parameters.
3. **Caddy Web Server**:
   - Configured unauthenticated LAN FastCGI access for `/avian/api/*` while preserving HTTP basic auth on external interfaces.

---

## 5. Florida Bat Species Monitored

`battybird` actively monitors and classifies 15 Florida bat species:

| Species Common Name | Scientific Nomenclature | Peak Echolocation Frequency | Roosting Habitat |
| :--- | :--- | :--- | :--- |
| **Brazilian Free-Tailed Bat** | *Tadarida brasiliensis* | 24–25 kHz | Bat houses, bridges, structures |
| **Seminole Bat** | *Lasiurus seminolus* | 38 kHz | Hanging Spanish moss in pines/oaks |
| **Eastern Red Bat** | *Lasiurus borealis* | 39–42 kHz | Tree canopy foliage |
| **Big Brown Bat** | *Eptesicus fuscus* | 28–30 kHz | Barns, attics, hollow trees |
| **Hoary Bat** | *Lasiurus cinereus* | 20–22 kHz | Tree foliage (seasonal migrant) |
| **Northern Yellow Bat** | *Lasiurus intermedius* | 32–34 kHz | Dead cabbage palm fronds |
| **Evening Bat** | *Nycticeius humeralis* | 35–37 kHz | Hollow trees, forest edges |
| **Southeastern Myotis** | *Myotis austroriparius* | 45–48 kHz | Cypress domes, rivers, caves |
| **Tricolored Bat** | *Perimyotis subflavus* | 42–44 kHz | Forested river edges, tree clumps |
| **Florida Bonneted Bat** | *Eumops floridanus* | 13–15 kHz (Audible) | Pine flatwoods, palm snags (Endangered) |

*Detailed species profiles: [docs/florida-bat-species.md](docs/florida-bat-species.md)*

---

## 6. Audio Playback Tool (`download_bat_recordings.py`)

Ultrasonic bat calls cannot be heard directly by human ears. The station provides [`scripts/download_bat_recordings.py`](scripts/download_bat_recordings.py) to time-expand and resample recordings into the human-audible spectrum:

```bash
# List all recorded bat species and call counts on battybird
python3 scripts/download_bat_recordings.py --list

# Download top 3 highest-confidence recordings for Brazilian free-tailed bat (0.1x speed)
python3 scripts/download_bat_recordings.py "Brazilian free-tailed bat"

# Fuzzy search by species name and immediately play on macOS
python3 scripts/download_bat_recordings.py seminole --count 3 --play

# Download recordings alongside their PNG spectrograms
python3 scripts/download_bat_recordings.py hoary --spectrogram --open
```

Output files are stored locally in `~/Downloads/Bat_Recordings/<Species>/` as 16-bit 48 kHz PCM WAVs.

---

## 7. Documentation Index

- 📘 [**Frame Modifications Guide**](docs/frame-modifications.md) — Comprehensive technical documentation of changes to `birdnetpi-frame`.
- 🌙 [**Nocturnal Cumulative Time Window**](docs/nocturnal-window.md) — Mathematical explanation of the dusk-to-dawn window and SQLite queries.
- 🎨 [**Art Styles & Asset Architecture**](docs/art-styles-and-assets.md) — Visual design, coordinate geometry, and the anatomical orientation audit.
- 🏠 [**Home Assistant & Apple Home**](docs/home-assistant-apple-home.md) — Daemon setup, entity mappings, and room organization.
- 🦇 [**Florida Bat Species Guide**](docs/florida-bat-species.md) — Field guide covering frequencies, flight behavior, and detector performance.
- 🛠️ [**System Architecture & Hardware**](docs/architecture.md) — Hardware sizing, ALSA configuration, and network routing.

---

## 8. Credits, Attribution & License

This ecosystem builds directly on the work of the open-source bioacoustics and e-ink communities:

- **[BirdNET & BirdNET-Lite](https://birdnet.cornell.edu/)** — K. Lisa Yang Center for Conservation Bioacoustics, Cornell Lab of Ornithology (Cornell University) and Chemnitz University of Technology.
- **[BirdNET-Pi](https://github.com/mcguirepr89/BirdNET-Pi)** — Originally created by **Patrick McGuire**, with ongoing community maintenance by **[Nachtzuster/BirdNET-Pi](https://github.com/Nachtzuster/BirdNET-Pi)**.
- **[BattyBirdNET-Pi](https://github.com/rdz-oss/BattyBirdNET-Pi) & [BattyBirdNET-Analyzer](https://github.com/rdz-oss/BattyBirdNET-Analyzer)** — Created by **rdz-oss**, extending BirdNET-Pi and BirdNET for ultrasonic bat echolocation detection.
- **[AvianVisitors](https://github.com/Twarner491/AvianVisitors)** — Created by **Twarner491**, providing the modern collage UI, PHP API (`avian/api/birdnet-api.php`), and e-ink frame software adapted for **Gothic Visitors**.
- **[Pimoroni Inky](https://github.com/pimoroni/inky)** — Driver foundation for the 13.3" Inky Impression Spectra 6 e-ink display.

### License
This documentation and supporting utility scripts are licensed under the [MIT License](LICENSE). Upstream BirdNET-Lite, BirdNET-Pi, BattyBirdNET-Pi, and AvianVisitors components remain under their respective upstream licenses (including **CC BY-NC-SA 4.0**).
