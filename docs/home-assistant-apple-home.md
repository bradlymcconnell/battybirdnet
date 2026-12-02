# Home Assistant & Apple Home Integration

This document outlines the bidirectional integration between **BirdFrame (`birdframe`)**, **BattyBirdNET-Pi (`battybird`)**, **Home Assistant**, and **Apple Home**.

---

## 1. Architecture & Communication Flow

BirdFrame runs a dedicated background API service (`birdframe-api.service`) on TCP port `8088`. The service maintains state synchronization with Home Assistant over the local REST API and WebSocket bus:

```mermaid
flowchart LR
    subgraph AppleHome["Apple Home (iOS / macOS)"]
        Room["Room: 'Bird Frame'"]
        Switches["Virtual Switches\n• birds:sketch\n• bats:cartoon\n• battybird (Bats)\n• Refresh Display"]
    end

    subgraph HomeAssistant["Home Assistant (homeassistant.local:8123)"]
        Area["Area: bird_frame"]
        InputSelects["Input Selects:\n• birdframe_active_node\n• birdframe_bird_style\n• birdframe_bat_style\n• birdframe_art_style"]
        Automations["Sync Automations & Sun Trigger"]
    end

    subgraph FramePi["BirdFrame (birdframe.local:8088)"]
        Daemon["birdframe-api.service"]
        ConfigManager["~/.birdframe/config.toml"]
        InkyDriver["Inky Impression Hardware"]
    end

    AppleHome <-->|HomeKit Bridge| HomeAssistant
    HomeAssistant <-->|HTTP / REST (Port 8088)| Daemon
    Daemon <--> ConfigManager
    ConfigManager --> InkyDriver
```

---

## 2. Home Assistant Entities

All BirdFrame controls belong to the dedicated **"Bird Frame"** area (`area_id: bird_frame`) in Home Assistant:

### Core Input Selects
| Entity ID | Friendly Name | Available Options | Purpose |
| :--- | :--- | :--- | :--- |
| `input_select.birdframe_active_node` | BirdFrame Active Node | `Automatic (Day/Night)`, `birdnetpi (Birds)`, `battybird (Bats)` | Station source selection. In Automatic mode, toggles between Birds at 08:30 and Bats at 17:00. |
| `input_select.birdframe_bird_style` | BirdFrame Bird Style | `birds:sketch`, `birds:cartoon`, `birds:vintage` | Dedicated style memory for diurnal birds. |
| `input_select.birdframe_bat_style` | BirdFrame Bat Style | `bats:cartoon`, `bats:vintage`, `bats:sketch` | Dedicated style memory for nocturnal bats. |
| `input_select.birdframe_art_style` | BirdFrame Art Style | All 6 styles unified | Master style selector synced bidirectionally with the frame. |
| `input_button.birdframe_refresh_display` | Refresh BirdFrame | Push button | Immediately triggers a full electrophoretic hardware e-ink refresh. |

---

## 3. Apple Home Integration via HomeKit

Apple Home does not natively support multi-option dropdown selectors (`input_select`). To surface these controls seamlessly in Apple Home on iPhone, iPad, Mac, and Apple Watch, Home Assistant creates **Virtual Template Switches**:

### Virtual Switches Mapped in Apple Home:
1. **Station Toggles**:
   - `switch.birdframe_node_automatic` ("Frame: Automatic")
   - `switch.birdframe_node_birds` ("Frame: Birds (birdnetpi)")
   - `switch.birdframe_node_bats` ("Frame: Bats (battybird)")
2. **Bat Style Toggles**:
   - `switch.birdframe_style_bats_cartoon` ("Bat Style: Cartoon Cave")
   - `switch.birdframe_style_bats_vintage` ("Bat Style: Vintage Audubon")
   - `switch.birdframe_style_bats_sketch` ("Bat Style: Gothic Specimen")
3. **Bird Style Toggles**:
   - `switch.birdframe_style_birds_sketch` ("Bird Style: Sketch Collage")
   - `switch.birdframe_style_birds_cartoon` ("Bird Style: Cartoon Perch")
   - `switch.birdframe_style_birds_vintage` ("Bird Style: Vintage Plate")
4. **Hardware Action**:
   - `switch.birdframe_trigger_refresh` ("Refresh Frame Display")

### Apple Home Room Configuration:
- **Room**: `Bird Frame`
- All 10 virtual switches and trigger buttons are placed directly in the `Bird Frame` room.
- Toggling any switch immediately sends an API call to `http://birdframe.local:8088/api/set_config` and updates the physical e-ink panel.

---

## 4. State Persistence & Two-Way Sync Logic

When the user changes a setting via Apple Home or Home Assistant:
1. Home Assistant updates the input select state.
2. The automation sends an HTTP POST to `birdframe:8088/api/set_config`.
3. The daemon writes the updated value to `~/.birdframe/config.toml`.
4. If `bird_style` or `bat_style` is modified, the daemon updates the respective station memory key.
5. When `active_node` transitions from Day to Night, the daemon reads the saved `bat_style` and applies it automatically without user intervention.
