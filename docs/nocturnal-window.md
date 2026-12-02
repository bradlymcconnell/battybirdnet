# Cumulative Dusk-to-Dawn Nocturnal Time Window Architecture

This document details the mathematical and database query architecture developed to solve the **"Midnight Boundary Problem"** and **"Sliding Window Evaporation Problem"** inherent in standard acoustic wildlife monitors when applied to nocturnal bats.

---

## 1. The Problem with Standard Wildlife Time Windows

Standard BirdNET-Pi monitoring operates under one of two paradigms:
1. **Calendar Day Mode (`hours = "today"`)**:
   - Queries `Date = CURRENT_DATE` (i.e. `00:00:00` to now).
   - Designed for diurnal birds that sleep at night and sing from dawn to dusk.
2. **Sliding $N$-Hour Mode (`hours = 12` or `hours = 24`)**:
   - Queries `DATETIME(Date || ' ' || Time) >= DATETIME('now', '-N hours')`.

### Why These Fail for Nocturnal Bats:

```
[ Day 1: Sunset 17:30 ] -------- [ Midnight 00:00 ] -------- [ Day 2: Sunrise 07:00 ]
  Early Emergence Calls               Midnight Reset              Morning Coffee View
  (Seminole Bat, Red Bat)             WIPES DATABASE!             ZERO CALLS DISPLAYED!
```

1. **The Midnight Boundary Crash (`hours = "today"`)**:
   - Bat activity begins during twilight emergence (e.g. 5:15 PM – 7:00 PM).
   - At `00:00:01`, the date rolls over.
   - All evening detections (e.g. 5,000 Brazilian free-tailed bat calls and rare big brown bat passes) instantly drop to zero.
   - At 1:00 AM, the frame displays only what passed between midnight and 1:00 AM.
2. **The Sliding Window Evaporation Problem (`hours = 12`)**:
   - At 10:00 PM, calls from 6:00 PM are visible (4 hours old).
   - By 7:00 AM the next morning, 6:00 PM calls are 13 hours old and evaporate off the left edge of the query window.
   - The user reviewing the frame during morning coffee loses the peak foraging passes that occurred earlier that night.

---

## 2. The Solution: Fixed-Anchor Cumulative Dusk-to-Dawn Window

To accurately reflect nocturnal biology, the query window must:
1. **Anchor to Dusk**: Fix the lower bound to the start of the evening (default: `17:00:00` / 5:00 PM).
2. **Accumulate Continuously**: Keep the lower bound static all night long. Calls never evaporate.
3. **Cross the Midnight Boundary**: Before midnight, anchor to `today 17:00:00`. After midnight, anchor to `yesterday 17:00:00`.
4. **Persist Through the Following Day**: Since bats do not call during daylight, the complete cumulative summary from the night before remains on screen all day until the next dusk cycle begins at 17:00.

```mermaid
timeline
    title Cumulative Dusk-to-Dawn Lifecycle
    17:00 (Dusk Anchor) : Window opens at today 17:00:00 : Early twilight emergence calls begin
    21:00 (Peak Hunting) : Query spans 17:00 to 21:00 (4 hours) : Thousands of echolocation passes
    23:59 (Pre-Midnight) : Query spans 17:00 to 23:59 (7 hours) : All evening species displayed
    00:01 (Post-Midnight) : Query anchors to yesterday 17:00:00 : ZERO CALLS LOST (Seamless continuation)
    04:00 (Late Night) : Query spans yesterday 17:00 to 04:00 (11 hours) : Full nocturnal roster
    08:30 (Morning Coffee) : Frame shows complete overnight results : Displays until day mode or next dusk
    17:00 (Next Dusk) : Window rolls over to new date : Cycle begins anew
```

---

## 3. Implementation Details

### Client-Side Timestamp Synthesis (`display.py`)

On `birdframe`, `display.py` calculates the exact ISO-8601 timestamp string:

```python
from datetime import datetime, timedelta

def get_dusk_anchor(dusk_hour=17):
    """
    Computes the fixed start datetime for the active nocturnal period.
    If current local hour >= dusk_hour: today at dusk_hour:00:00
    If current local hour < dusk_hour: yesterday at dusk_hour:00:00
    """
    now = datetime.now()
    if now.hour >= dusk_hour:
        start_dt = now.replace(hour=dusk_hour, minute=0, second=0, microsecond=0)
    else:
        start_dt = (now - timedelta(days=1)).replace(hour=dusk_hour, minute=0, second=0, microsecond=0)
    return start_dt
```

When querying the API:
```text
GET /avian/api/birdnet-api.php?action=recent&hours=dusk-to-dawn&dusk_hour=17&since=2026-10-17%2017:00:00
```

### Server-Side SQLite Execution (`birdnet-api.php`)

On `battybird`, `birdnet-api.php` evaluates the query parameters:

```php
$hoursParam = strtolower(trim((string)($_GET['hours'] ?? '24')));
$sinceParam = $_GET['since'] ?? null;

if ($sinceParam !== null && is_string($sinceParam) && trim($sinceParam) !== '') {
    // 1. Explicit timestamp lower bound
    $hours = 'since';
    $where = "DATETIME(Date||' '||Time) >= DATETIME(:since) AND DATETIME(Date||' '||Time) <= DATETIME(:anchor)";
    $bind = [':since' => trim($sinceParam), ':anchor' => $ctx['anchor']];
} elseif (in_array($hoursParam, ['dusk-to-dawn', 'dusk_to_dawn', 'night', 'tonight', 'dusk'], true)) {
    // 2. Server-side dusk computation fallback
    $duskHour = (int)($_GET['dusk_hour'] ?? 17);
    $timePart = explode(' ', $ctx['anchor'])[1] ?? '00:00:00';
    $nowHour = (int)substr($timePart, 0, 2);
    if ($nowHour >= $duskHour) {
        $sinceDate = $ctx['today'];
    } else {
        $sinceDate = date('Y-m-d', strtotime('-1 day', strtotime($ctx['today'])));
    }
    $sinceTime = sprintf('%s %02d:00:00', $sinceDate, $duskHour);
    $hours = 'dusk-to-dawn';
    $where = "DATETIME(Date||' '||Time) >= DATETIME(:since) AND DATETIME(Date||' '||Time) <= DATETIME(:anchor)";
    $bind = [':since' => $sinceTime, ':anchor' => $ctx['anchor']];
}
```

The SQLite query executes against `birds.db`:
```sql
SELECT 
    Sci_Name AS sci,
    Com_Name AS com,
    COUNT(*) AS n,
    MAX(Confidence) AS best_conf,
    MAX(DATETIME(Date||' '||Time)) AS last_seen
FROM detections
WHERE DATETIME(Date||' '||Time) >= '2026-10-17 17:00:00'
  AND DATETIME(Date||' '||Time) <= '2026-10-18 09:03:38'
GROUP BY Sci_Name, Com_Name
ORDER BY n DESC;
```

---

## 4. Date Range Formatting on Displays

Because the nocturnal window frequently spans two calendar dates, display banners must clearly state the active window:
- In `display.py`:
  ```python
  active_date = active_night_date(now, dusk_hour=17) # "2026-10-17"
  dt_active = datetime.strptime(active_date, "%Y-%m-%d")
  next_day = dt_active + timedelta(days=1)
  date_span_str = f"{dt_active.strftime('%B %d')}–{next_day.strftime('%d')}"
  # Output: "October 17–18"
  ```
- Subtitle rendered on plates and headers:
  `• Dusk to Dawn • October 17–18 •`
