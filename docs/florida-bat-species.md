# Florida Bat Species Acoustic Field Guide

This document catalogs the 15 bat species monitored by the **BattyBirdNET-Pi** station (`battybird`) in Central Florida, their ultrasonic echolocation profiles, call parameters, and visual identification notes.

---

## 1. Ultrasonic Frequency Spectrum Overview

Bat echolocation calls fall primarily between **15 kHz and 120 kHz**, far exceeding the upper limit of human hearing (~20 kHz in youth, ~14 kHz in adults):

```
Audible Sound               Low Ultrasonic                    Mid Ultrasonic                     High Ultrasonic
[ 0 kHz -------- 20 kHz ]   [ 20 kHz -------- 40 kHz ]        [ 40 kHz -------- 60 kHz ]         [ 60 kHz ------ 120 kHz ]
 Human Hearing              Brazilian Free-tailed Bat         Seminole Bat                       Myotis species
 Songbirds & Owls           Big Brown Bat                     Eastern Red Bat                    Evening Bat harmonics
                            Hoary Bat                         Tricolored Bat
```

---

## 2. Florida Bat Species Reference Catalog

### 1. Brazilian Free-Tailed Bat (*Tadarida brasiliensis*)
* **Abundance in Florida**: Extremely abundant (colonial rooster in bat houses, bridges, and Spanish moss).
* **Call Profile**:
  - Frequency Range: **20 kHz – 32 kHz**
  - Characteristic Frequency (Peak): **~24–25 kHz**
  - Call Structure: Narrowband, quasi-constant frequency (QCF) search calls with shallow downward frequency modulation (FM).
* **Detector Performance**: Accounts for the vast majority of nocturnal passes (often 5,000–15,000+ detections per night on `battybird`).

### 2. Seminole Bat (*Lasiurus seminolus*)
* **Abundance in Florida**: Very common woodland bat; roosts in clumps of hanging Spanish moss (*Tillandsia usneoides*) on live oaks and pines.
* **Call Profile**:
  - Frequency Range: **32 kHz – 46 kHz**
  - Characteristic Frequency (Peak): **~38 kHz**
  - Call Structure: Steep curved frequency-modulated (FM) sweep ending in a short shallow tail.
* **Behavior**: One of the earliest bats to emerge at twilight, frequently detected right around dusk (5:15 PM – 6:00 PM).

### 3. Eastern Red Bat (*Lasiurus borealis*)
* **Abundance in Florida**: Common foliage rooster with bright brick-red pelage and distinctive white shoulder patches.
* **Call Profile**:
  - Frequency Range: **34 kHz – 50 kHz**
  - Characteristic Frequency (Peak): **~39–42 kHz**
  - Call Structure: Variable FM pulses with distinctive alternating high-low frequencies during hunting maneuvers.

### 4. Big Brown Bat (*Eptesicus fuscus*)
* **Abundance in Florida**: Common throughout central and northern Florida.
* **Call Profile**:
  - Frequency Range: **25 kHz – 45 kHz**
  - Characteristic Frequency (Peak): **~28–30 kHz**
  - Call Structure: Powerful, loud FM sweep dropping smoothly into a 28 kHz knee.

### 5. Hoary Bat (*Lasiurus cinereus*)
* **Abundance in Florida**: Seasonal migrant; Florida's most striking bat with frosted silver-tipped fur and a golden-buff throat collar.
* **Call Profile**:
  - Frequency Range: **18 kHz – 28 kHz**
  - Characteristic Frequency (Peak): **~20–22 kHz**
  - Call Structure: Low-frequency cruising search calls, often audible to young human ears without a detector.

### 6. Northern Yellow Bat (*Lasiurus intermedius*)
* **Abundance in Florida**: Common in coastal and lowland pine flatwoods; strictly associates with cabbage palms (*Sabal palmetto*) and Spanish moss.
* **Call Profile**:
  - Frequency Range: **28 kHz – 38 kHz**
  - Characteristic Frequency (Peak): **~32–34 kHz**

### 7. Evening Bat (*Nycticeius humeralis*)
* **Abundance in Florida**: Very common forest and suburban bat.
* **Call Profile**:
  - Frequency Range: **32 kHz – 45 kHz**
  - Characteristic Frequency (Peak): **~35–37 kHz**

### 8. Southeastern Myotis (*Myotis austroriparius*)
* **Abundance in Florida**: Common around wetlands, cypress domes, and rivers.
* **Call Profile**:
  - Frequency Range: **40 kHz – 65 kHz**
  - Characteristic Frequency (Peak): **~45–48 kHz**
  - Call Structure: Very steep broadband FM sweeps suited for clutter-rich forest canopies and water trawling.

### 9. Tricolored Bat (*Perimyotis subflavus*)
* **Abundance in Florida**: Small woodland bat with distinct three-banded individual hairs.
* **Call Profile**:
  - Frequency Range: **40 kHz – 55 kHz**
  - Characteristic Frequency (Peak): **~42–44 kHz**

### 10. Florida Bonneted Bat (*Eumops floridanus*)
* **Abundance in Florida**: Critically endangered endemic species; largest bat in Florida.
* **Call Profile**:
  - Frequency Range: **10 kHz – 20 kHz**
  - Characteristic Frequency (Peak): **~13–15 kHz**
  - Call Structure: Deep, resonant low-frequency calls that are fully audible to human ears as loud, high-pitched chirps.

---

## 3. Acoustic Downloader Verification

Using `scripts/download_bat_recordings.py`, ultrasonic calls can be pitch-expanded by 10x ($0.1\times$ speed) and resampled to 48 kHz PCM audio, shifting a 25 kHz Brazilian free-tailed bat call down to 2.5 kHz for clear listening:

```bash
python3 scripts/download_bat_recordings.py "Brazilian free-tailed bat" --count 3 --play
```
