# Modifications to BirdNET-Pi Frame (`birdnetpi-frame`)

This document provides a comprehensive technical breakdown of all architectural, API, and rendering modifications implemented in the [`birdnetpi-frame`](https://github.com/bradlymcconnell/birdnetpi-frame) repository to support **BattyBirdNET-Pi** nocturnal monitoring.

---

## 1. Overview of Frame Changes

The original `birdnetpi-frame` was designed strictly for daytime bird monitoring:
- Polling a single BirdNET-Pi host at `http://birdnetpi.local` or via static IP.
- Querying detections using `hours = "today"` (midnight 00:00 to now) or sliding hours (`hours = 24`).
- Rendering sketches using the single `shoot.py` collage engine.

To support dual-station nocturnal operation and ultrasonic bat monitoring, the frame firmware (`patched_source/display.py`, `avian/api/birdnet-api.php`, and associated background daemons) underwent a major architectural overhaul:

```mermaid
flowchart TD
    subgraph Config["Configuration Engine (~/.birdframe/config.toml)"]
        ActiveNode["active_node: Automatic (Day/Night)"]
        Schedules["auto_day_start: 08:30 | auto_night_start: 17:00"]
        StyleMemory["bird_style: sketch | bat_style: cartoon"]
        HoursMode["hours: dusk-to-dawn | dusk_hour: 17"]
    end

    subgraph DataFetch["fetch_recent() & API Routing"]
        TimeEval{"Hour >= 17:00 or < 08:30?"}
        TimeEval -->|Night / Bats| BatQuery["Query battybird (battybird.local)\nFixed Anchor: since=YYYY-MM-DD 17:00:00"]
        TimeEval -->|Day / Birds| BirdQuery["Query birdnetpi (birdnetpi.local)\nMidnight Anchor: hours=today"]
    end

    subgraph RenderEngine["Renderer Dispatch (display.py)"]
        StyleSelect{"Effective Style?"}
        StyleSelect -->|Cartoon / Cave| CaveBats["render_cartoon_cave_bats()\n• Cave stalactite depth sorting\n• Hanging bats & wood plaques\n• Supports 1-8 concurrent species (2-tier layout)"]
        StyleSelect -->|Vintage / Audubon| VintageBats["render_vintage_audubon_bats()\n• 1800s Folio lithograph plates\n• Gothic Visitors header\n• Supports 1-8 concurrent species (2-row grid)"]
        StyleSelect -->|Sketch / Gothic| GothicEtching["render_naturalist_specimen_plate()\n• Thorny bramble border\n• Real-time lunar phase medallion\n• Dual-show (Roost + Flight wingspan)\n• Supports 1-8 species tiers"]
    end

    Config --> DataFetch
    DataFetch --> RenderEngine
    RenderEngine --> EInk["Inky Impression 13.3-inch (1200x1600 Portrait)"]
```

---

## 2. Dynamic Day/Night Schedule & Node Switching

In `patched_source/display.py`, the configuration loader evaluates time boundaries and station preferences:

```python
def load_config(path="~/.birdframe/config.toml"):
    # Load TOML settings
    ...
    now_str = datetime.now().strftime("%H:%M")
    day_start = cfg.get("auto_day_start", "08:30")
    night_start = cfg.get("auto_night_start", "17:00")
    
    active_node = cfg.get("active_node", "Automatic (Day/Night)")
    
    if active_node == "Automatic (Day/Night)":
        # Day: 08:30 to 17:00 -> Diurnal Birds
        # Night: 17:00 to 08:30 -> Nocturnal Bats
        if day_start <= now_str < night_start:
            eff = "birds"
            cfg["base_url"] = cfg.get("bird_url", "http://birdnetpi.local")
            cfg["hours"] = "today"
            cfg["style"] = cfg.get("bird_style", "sketch")
            cfg["shoot_title"] = cfg.get("bird_title", "Avian Visitors")
        else:
            eff = "bats"
            cfg["base_url"] = cfg.get("bat_url", "http://battybird.local")
            cfg["hours"] = "dusk-to-dawn"
            cfg["style"] = cfg.get("bat_style", "cartoon")
            cfg["shoot_title"] = cfg.get("bat_title", "Gothic Visitors")
```

### Key Operational Characteristics:
1. **Home Assistant Solar Integration & Sunset Trigger**: The daemon queries `sun.sun` from Home Assistant. When `sun.sun` transitions to `below_horizon` (exact local sunset), the frame switches automatically to Bats. If Home Assistant is offline, it falls back to the local schedule (`auto_night_start`, default 18:50).
2. **Morning Coffee Window**: Overnight bat activity remains on display through early morning until `auto_day_start` (default `08:30` AM). This preserves overnight nocturnal statistics during morning coffee rather than clearing prematurely at astronomical sunrise.
3. **Automatic Reset of Manual Overrides**: If a user selects a manual node override (`birdnetpi (Birds)` or `battybird (Bats)`) via Apple Home or Home Assistant, the daemon automatically resets the selection back to `Automatic (Day/Night)` at the next schedule boundary (sunset or 08:30 AM), preventing the display from remaining permanently locked onto one station.
4. **State-Gate Persistence in `display.py`**: In addition to detection signatures, `state.json` tracks `last_mode`, `last_style`, `last_base_url`, and `last_hours`. This guarantees that periodic 15-minute cron/timer updates will never trigger a false `"no change; skip"` during day/night or style transitions.
5. **Independent Style Memory**: Selecting `bats:cartoon` for night does not interfere with `birds:sketch` for day. Preferences are saved independently under `bird_style` and `bat_style`.

---

## 3. Cumulative Dusk-to-Dawn Nocturnal Query Engine

In standard BirdNET-Pi, rolling counts reset at midnight (`00:00:00`). For bats, midnight falls directly in the center of the foraging window:
- Evening detections (e.g. 9:00 PM to 11:59 PM) vanished at 12:01 AM.
- Sliding 12h or 24h windows caused early emergence calls to fall off the left edge of the time window hour by hour.

### The Fixed Lower-Bound Solution
The frame now passes a strictly anchored timestamp to `birdnet-api.php`:

```python
def fetch_recent(base, hours, timeout, auth=None, dusk_hour=17):
    hours_mode = str(hours).lower().strip()
    if hours_mode in ('dusk-to-dawn', 'dusk_to_dawn', 'night', 'tonight', 'dusk'):
        now = datetime.now()
        if now.hour >= dusk_hour:
            # Current evening: anchor to today at 17:00
            start_dt = now.replace(hour=dusk_hour, minute=0, second=0, microsecond=0)
        else:
            # Past midnight (00:00 to 16:59): anchor to yesterday at 17:00
            start_dt = (now - timedelta(days=1)).replace(hour=dusk_hour, minute=0, second=0, microsecond=0)
            
        since_str = start_dt.strftime("%Y-%m-%d %H:%M:%S")
        url = f"{base.rstrip('/')}/avian/api/birdnet-api.php?action=recent&hours=dusk-to-dawn&dusk_hour={dusk_hour}&since={urllib.parse.quote(since_str)}"
```

On `battybird`, `birdnet-api.php` executes:
```php
if ($sinceParam !== null) {
    $where = "DATETIME(Date||' '||Time) >= DATETIME(:since) AND DATETIME(Date||' '||Time) <= DATETIME(:anchor)";
    $bind = [':since' => trim($sinceParam), ':anchor' => $ctx['anchor']];
}
```
**Result**: Once a bat species is detected tonight, it permanently remains on screen for the rest of the night and following morning, accumulating counts seamlessly across midnight.

---

## 4. Tri-Mode Aesthetics for Nocturnal Bats

The rendering engine in `display.py` features three specialized art styles for bats:

### A. Cartoon Cave Bats (`bats:cartoon` / `render_cartoon_cave_bats`)
- **Visual Scene**: Whimsical storybook bat caricatures hanging upside-down inside a deep atmospheric limestone cave (`assets/cartoon_bats/cave_background.png`).
- **1-8 Species Responsive Cavern Layout**:
  - $N=1$: Centered hero bat on deep stalactite.
  - $N=2$: Symmetrical dual roosting perches.
  - $N=3$: Triangular staggered cave formation.
  - $N=4$: Quad-tier cave ledge arrangement.
  - $N=5$: 5-bat staggered depth distribution across ceiling stalactites.
  - $N=6$: 2 tiers of 3 bats (Upper ceiling at $y=180$, Mid-cavern stalactites at $y=800$).
  - $N=7$: 4 upper stalactite bats + 3 lower cavern bats (verified with peak 7-species Florida nights).
  - $N=8$: 2 balanced rows of 4 bats with custom stalactite rock anchors for Row 2.
- **Carved Wood Plaques**: Rustic weathered woodgrain plaques rendered with `Balsamiq Sans` typography displaying Common Name and Call Counts.

### B. Vintage Audubon Plates (`bats:vintage` / `render_vintage_audubon_bats`)
- **Visual Scene**: Classical 19th-century naturalist color folio lithographs on antique deckled ivory paper.
- **Header & Footer**: `CHIROPTERA • NOCTURNAL VISITORS` with title `Gothic Visitors`, date span, total call tally, and species count.
- **1-8 Species Responsive Grid Math**:
  - $N=1$: Hero plate ($860 \times 1260\text{px}$).
  - $N=2$: 2 vertical plates ($1000 \times 630\text{px}$).
  - $N=3$: 1 top ($520 \times 640\text{px}$), 2 bottom ($520 \times 640\text{px}$).
  - $N=4$: $2 \times 2$ grid of $520 \times 640\text{px}$ plates.
  - $N=5$: 2 large top plates ($520 \times 640\text{px}$) + 3 compact bottom plates ($350 \times 660\text{px}$).
  - $N=6$: 2 rows of 3 plates ($350 \times 640\text{px}$).
  - $N=7$: 3 top plates ($350 \times 640\text{px}$) + 4 bottom plates ($260 \times 640\text{px}$).
  - $N=8$: 2 balanced rows of 4 plates ($260 \times 640\text{px}$).
  - Dynamic typography with proportional font scaling for plates narrower than $300\text{px}$.

### C. Gothic Victorian Specimen Plate (`bats:sketch` / `render_naturalist_specimen_plate`)
- **Visual Scene**: High-contrast Victorian copperplate engraving / Albrecht Dürer woodcut on aged cream parchment.
- **Border & Periphery**: Hand-drawn thorny bramble vine border with corner rosettes (`draw_thorny_border`).
- **Astronomical Lunar Phase**: Upper-right astronomical medallion displaying real-time lunar phase and percentage illumination calculated from UTC timestamps (`draw_moon_medallion`).
- **Dual-Show Specimen Tiers (1-8 Species)**: Every detected species features:
  - *Left*: Roosting bat hanging upside down, claws grasping a thorny perch branch.
  - *Right*: Dynamic in-flight wingspread bat.
  - *Center Plaque*: Two-line engraved cartouche with common name, scientific name, and call counts.
  - Scales gracefully from 1 hero tier down through 8 condensed tiers ($270\text{px}$ flight wingspan, $110\text{px}$ roosting bat, $36\text{px}$ engraved plaque height).

---

## 5. Strict Anatomical Orientation Audit

During asset development with generative diffusion models, an anatomical defect was identified: models frequently anchor feet to a ceiling but draw the bat's head and ears upright (pointing back into the ceiling).

To maintain biological fidelity, **100% of the 45 bat assets** were audited and normalized:
1. **Claws / Hind Feet**: Anchored strictly at the **TOP** of the image.
2. **Body & Folded Wings**: Centered in the middle.
3. **Head, Muzzle, and Ears**: Pointing strictly **DOWNWARD** toward the floor.
4. **Transparent Cutouts**: Processed with 4-way flood-fill background removal (`clean_white_bg`) preserving outer contours without fringing.

---

## 6. Home Assistant & Apple Home Integration

A lightweight FastAPI background daemon (`birdframe-api.service`, port `8088`) runs on `birdframe`:
- Subscribes to Home Assistant states and publishes frame status.
- Exposes controls:
  - `input_select.birdframe_active_node`: `["Automatic (Day/Night)", "birdnetpi (Birds)", "battybird (Bats)"]`
  - `input_select.birdframe_bird_style`: `["birds:sketch", "birds:cartoon", "birds:vintage"]`
  - `input_select.birdframe_bat_style`: `["bats:cartoon", "bats:vintage", "bats:sketch"]`
  - `input_select.birdframe_art_style`: Master 6-style selector.
  - `input_button.birdframe_refresh_display`: Immediate e-ink hardware refresh.
- Configured in Home Assistant under the dedicated **"Bird Frame"** room and bridged to Apple Home via HomeKit.
