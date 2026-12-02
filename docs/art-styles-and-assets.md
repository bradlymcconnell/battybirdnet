# Art Styles & Nocturnal Bat Asset Architecture

This document specifies the aesthetic rendering pipelines, visual layouts, and the strict anatomical orientation standards established for displaying bat detections on the 13.3-inch Inky Impression e-ink frame (`birdframe`).

---

## 1. Tri-Mode Aesthetics for Nocturnal Bats

The BirdFrame rendering engine provides three distinct visual interpretations for bat detections, selectable via Home Assistant or configuration:

| Style Selector | Display Function | Background / Medium | Key Visual Elements |
| :--- | :--- | :--- | :--- |
| **`bats:cartoon`** | `render_cartoon_cave_bats` | Atmospheric Limestone Cavern (`cave_background.png`) | • Storybook cartoon bats hanging from stalactites.<br>• Staggered depth layering (1 to 8 species across 2 cavern tiers).<br>• Carved woodgrain species plaques. |
| **`bats:vintage`** | `render_vintage_audubon_bats` | Antique Ivory Deckled Parchment (`bg_color = (250, 247, 240)`) | • 19th-century John James Audubon / John Gould color plates.<br>• "Gothic Visitors" ornate calligraphy header.<br>• Responsive 1-8 species multi-panel grid (up to 2 rows of 4 plates). |
| **`bats:sketch`** | `render_naturalist_specimen_plate` | Aged Cream Parchment with Thorny Border | • Victorian copperplate cross-hatch engravings.<br>• Real-time astronomical moon phase medallion.<br>• Dual-show presentation (roosting + flight wingspan, 1-8 species tiers). |

---

## 2. Anatomical Orientation Standard & Audit

### The Diffusion Model Prompt Defect
During asset generation using modern AI image models, an anatomical failure mode consistently emerged:
- When prompted with *"bat hanging upside down by its claws"*, models frequently attached feet to a branch at the top, but drew the bat's head and ears upright (pointing upwards toward the ceiling).
- In biological reality, a roosting bat hanging by its hind claws has its head, muzzle, and ears pointing **DOWNWARD** toward the floor/ground.

### The Uniform Biological Standard
Every asset in the repository conforms strictly to the following anatomical orientation:

```
    ══════════════════════════════════════ [ Ceiling / Perch / Branch ]
                   ││   ││
                   ╚╝   ╚╝                   [ Tiny Hind Claws / Feet ]
                  ╱       ╲
                 │  WINGS  │                 [ Folded Wings / Torso ]
                 │ WRAPPED │
                  ╲       ╱
                     ▼▼                      [ Downward-Pointing Head & Muzzle ]
                    ╱  ╲
                   ╱    ╲                    [ Hanging Ears Pointing Downward ]
```

### Remediation Protocol
For any asset generated with inverted head/ear orientation:
1. **180° Inversion**: The image is rotated 180° so the head hangs at the bottom.
2. **Top Perch / Foot Scrubbing**: Extraneous perches, twigs, or inverted duplicate feet are removed using custom polygon masking and flood-fill alpha removal.
3. **Forehead Re-contouring**: The bat's upper head and fur contour are redrawn with natural zigzag hair outlines (`ImageDraw.polygon`).
4. **Transparent Cutout BFS**: A 4-way breadth-first search flood-fill (`clean_white_bg`, threshold 240) removes solid backgrounds without halo artifacts.

---

## 3. Complete Bat Species Asset Manifest

The repository maintains 45 production-ready transparent assets across 15 native Florida & North American bat species:

| Species Common Name | Scientific Nomenclature | Cartoon (`assets/cartoon_bats/`) | Vintage (`assets/vintage_bats/`) | Gothic Roost / Flight (`assets/gothic/`) |
| :--- | :--- | :--- | :--- | :--- |
| **Brazilian Free-Tailed Bat** | *Tadarida brasiliensis* | `tadarida-brasiliensis.png` | `tadarida-brasiliensis.png` | `tadarida-brasiliensis.png`<br>`tadarida-brasiliensis-flight.png` |
| **Eastern Red Bat** | *Lasiurus borealis* | `lasiurus-borealis.png` | `lasiurus-borealis.png` | `lasiurus-borealis.png`<br>`lasiurus-borealis-flight.png` |
| **Seminole Bat** | *Lasiurus seminolus* | `lasiurus-seminolus.png` | `lasiurus-seminolus.png` | `lasiurus-seminolus.png`<br>`lasiurus-seminolus-flight.png` |
| **Big Brown Bat** | *Eptesicus fuscus* | `eptesicus-fuscus.png` | Fallback / Plate | Fallback / Etching |
| **Little Brown Bat** | *Myotis lucifugus* | `myotis-lucifugus.png` | `myotis.png` | Fallback / Etching |
| **Hoary Bat** | *Lasiurus cinereus* | `lasiurus-cinereus.png` | `lasiurus-cinereus.png` | `lasiurus-cinereus.png`<br>`lasiurus-cinereus-flight.png` |
| **Northern Yellow Bat** | *Lasiurus intermedius* | `lasiurus-intermedius.png` | `lasiurus-intermedius.png` | `lasiurus-intermedius.png`<br>`lasiurus-intermedius-flight.png` |
| **Townsend's Big-Eared Bat** | *Corynorhinus townsendii* | `corynorhinus-townsendii.png` | `corynorhinus-townsendii.png` | `corynorhinus-townsendii.png`<br>`corynorhinus-townsendii-flight.png` |
| **Rafinesque's Big-Eared Bat**| *Corynorhinus rafinesquii*| `corynorhinus-rafinesquii.png`| `corynorhinus-rafinesquii.png`| `corynorhinus-rafinesquii.png`<br>`corynorhinus-rafinesquii-flight.png`|
| **Southeastern Myotis** | *Myotis austroriparius* | `myotis-austroriparius.png` | `myotis-austroriparius.png` | Fallback / Etching |
| **Gray Bat** | *Myotis grisescens* | `myotis-grisescens.png` | `myotis-grisescens.png` | Fallback / Etching |
| **Evening Bat** | *Nycticeius humeralis* | `nycticeius-humeralis.png` | `nycticeius-humeralis.png` | Fallback / Etching |
| **Tricolored Bat** | *Perimyotis subflavus* | `perimyotis-subflavus.png` | `perimyotis-subflavus.png` | `perimyotis-subflavus.png`<br>`lasiurus-borealis-flight.png` |
| **Florida Bonneted Bat** | *Eumops floridanus* | `eumops-floridanus.png` | Fallback / Plate | Fallback / Etching |
| **Velvety Free-Tailed Bat** | *Molossus molossus* | `molossus-molossus.png` | Fallback / Plate | Fallback / Etching |

---

## 4. Multi-Species Layout Coordinate Geometry

### Cartoon Cave Bats (1200 × 1600 Canvas)
Stalactites are plotted with variable depth scaling to give a natural cavern environment:
```python
# (cx, top_y, width)
N_1 = [(600, 260, 360)]
N_2 = [(400, 260, 300), (800, 260, 300)]
N_3 = [(300, 240, 260), (600, 320, 270), (900, 240, 260)]
N_4 = [(230, 220, 230), (475, 340, 240), (725, 340, 240), (970, 220, 230)]
N_5 = [
    (180, 190, 215),  # Stalactite 1: Far left
    (390, 340, 225),  # Stalactite 2: Mid-left forward
    (600, 180, 230),  # Stalactite 3: Center high
    (810, 340, 225),  # Stalactite 4: Mid-right forward
    (1020, 190, 215)  # Stalactite 5: Far right
]
# N=6: 2 rows of 3 bats (Upper Ceiling & Mid-Cavern)
N_6 = [
    (250, 180, 220), (600, 240, 225), (950, 180, 220),
    (250, 800, 220), (600, 840, 225), (950, 800, 220)
]
# N=7: 4 upper ceiling bats + 3 lower cavern bats
N_7 = [
    (180, 175, 200), (460, 230, 205), (740, 175, 200), (1020, 230, 205),
    (280, 810, 215), (600, 840, 220), (920, 810, 215)
]
# N=8: 2 balanced rows of 4 bats with mid-cave stalactite rock anchors
N_8 = [
    (180, 175, 200), (460, 230, 205), (740, 175, 200), (1020, 230, 205),
    (180, 820, 200), (460, 870, 205), (740, 820, 200), (1020, 870, 205)
]
```

### Vintage Audubon Folio Plates (1200 × 1600 Canvas)
Header occupies $y = 45\text{ to }150\text{px}$; footer occupies $y = 1540\text{ to }1580\text{px}$.
- **$N=5$ Responsive Layout**:
  - **Top Row (2 plates)**: $W = 520\text{px}, H = 640\text{px}$ at $y = 170\text{px}$.
    - Plate 0: `(65, 170)`, Plate 1: `(615, 170)`
  - **Bottom Row (3 plates)**: $W = 350\text{px}, H = 660\text{px}$ at $y = 840\text{px}$.
    - Plate 2: `(50, 840)`, Plate 3: `(425, 840)`, Plate 4: `(800, 840)`
- **$N=6$ Responsive Layout**:
  - 2 rows of 3 plates ($W = 350\text{px}, H = 640\text{px}$ at $y=170$ and $y=840$).
- **$N=7$ Responsive Layout**:
  - **Top Row (3 plates)**: $W = 350\text{px}, H = 640\text{px}$ at `x = [50, 425, 800]`.
  - **Bottom Row (4 plates)**: $W = 260\text{px}, H = 640\text{px}$ at `x = [30, 320, 610, 900]`.
- **$N=8$ Responsive Layout**:
  - 2 rows of 4 plates ($W = 260\text{px}, H = 640\text{px}$ at $y=170$ and $y=840$).
  - Automatic typography downscaling: If plate card width $< 300\text{px}$, Common Name font reduces to $14\text{pt}$, Scientific Name to $11\text{pt}$, and call counts to $10\text{pt}$ to prevent clipping.
