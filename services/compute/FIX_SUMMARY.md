# Fix Summary: SPC Critical Count Consistency

## Problem
Same screen showed two different critical violation counts:
- Dashboard panel: **17** (I-chart + MR-chart violations)
- Process stability card: **15** (I-chart violations only)

## Root Cause
- `quality_dashboard.py` line ~174: `critical_count` = I-chart violations + MR-chart violations (`aux_violations`)
- `process_stability.py`: only evaluates the single series given (I-chart values), missing MR-chart violations

## Solution
Added `violations_override` parameter to `check_process_stability` so the dashboard can pass its pre-calculated combined violations (I + MR) to the check, ensuring both show the same number.

### Files Changed
1. **`rules/assumptions/process_stability.py`**
   - Added `violations_override: list[dict] | None = None` parameter
   - Skip `_nelson_violations` when override provided
   - Add `"source"` field to evidence (`"dashboard"` or `"check"`)

2. **`analyses/pipeline.py`**
   - Pass `violations_override` from context to `check_process_stability`

3. **`analyses/spc/quality_dashboard.py`**
   - Convert chart violations format (`message_tr` → `message`)
   - Pass `main_violations + aux_violations` as `violations_override`

4. **`analyses/test_pipeline.py`**
   - Added 5 tests in `TestProcessStabilityConsistency`

### Validation
```
pano kritik: 17
kart mesaji: Süreç KARARSIZ — 17 kritik Nelson ihlali (K1, K1, K2, K2, K2).
kart evidence critical_count: 17
kart evidence source: dashboard
```

### Test Results
```
295 passed, 0 failed
```