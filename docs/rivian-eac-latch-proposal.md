# Rivian: EPS steering-fault latch after brake-press disengage

Status: proposal and test plan. No code change is proposed for merge yet.

## Symptom

After a driver brake press disengages lateral control on a Rivian R1T Gen1 (RIVIAN_R1, Panda cuatro), the EPS can latch a permanent steering fault. The alert reads "LKAS Fault: Restart the car to engage" and requires a restart.

## Evidence (one captured event, Dec 10, segment 5 of a route)

Times are UTC.

- 23:33:23.740 to .743: our ACM_SteeringControl sends EacEn=1 with a live angle request (about 2.1 deg). EPS reports EacStatus=2, EacErr=0.
- 23:33:24.127: brake pressed.
- 23:33:24.142: car-side lkasDisable (userDisable).
- 23:33:24.156: openpilot carControl latActive=False.
- 23:33:24.160: EPS SteeringReduced=1.
- 23:33:24.164: first TX frame with EacEn=0. Angle request keeps going (1.3, 1.2, 1.1 ... deg) with EacEn=0.
- 23:33:24.171: EPS latch. Fault, StcFault, ToiFlt, ToiUnavailable, StcUnavailable all 1. EacStatus=4 (permanent). EacErr=7.
- The latch persists through at least 23:33:24.961 (checked in a 450-row window).

Checks that passed:

- ACM_SteeringControl counter is continuous (0 to 14, no gaps or repeats) across the window. Our counter is not the cause.
- Motorola decode of AngReq matches the carControl steeringAngleDeg (2.1 vs 2.10).

## Base rate (read-only scan over all local segments with clocks)

- 10 brake-press lateral disengages with EPS data.
- 1 latched (the event above).
- 9 did not latch.
- In 4 of the 9, our EacEn also fell 1 to 0 at the disengage with no latch. One of these was on the same route 2 minutes earlier.
- In 4 more, EacEn was already 0 before the disengage.

Conclusion: the EacEn=0 frame alone does not reliably latch the EPS. The latch is intermittent and its trigger is not isolated.

## Hypotheses

- H1: our EacEn 1 to 0 frame, sent while the EPS still reports SteeringReduced, causes the latch. Weakened by the base rate.
- H2: the car-side brake disengage moves the EPS into a state that latches a fault regardless of our frame. Consistent with the data. Not separated from H1.
- Not supported: the 23:34 UTC startup block (17:34 Central). It was OffroadMode=1 (hardwared not_always_offroad), not the steering fault.

## Candidate changes (none validated)

- A. Keep EacEn=1 for N frames after latActive drops. Rejected: keeps commanding steering after a driver disengage. Unsafe.
- B. Hold the angle request at the measured angle with EacEn=0 instead of continuing to ramp it. Low risk; no evidence it prevents the latch.
- C. Gate the EacEn=0 frame on EPS SteeringReduced. Not supported by current data; the 4 non-latching drops were not compared against SteeringReduced state.

## Test plan (requires explicit approval; not run)

Bench only, on the device, with: Park, zero speed, off-road, Panda controls off. Stage any test bundle over SSH with SHA-256 verified. No firmware, safety, or Panda changes.

1. Log EPS SteeringReduced, EacEn, and EacStatus with timing over repeated brake-press disengages (target 20 or more).
2. Compare latch rate for the current EacEn 1 to 0 timing against a variant that differs only in when EacEn drops (for example, gated on SteeringReduced). Never keep EacEn=1 after a driver disengage.
3. Only if H1 is supported, evaluate B or C on the bench with a fresh review.

## Not included

- No outbound push or GitHub fork. Local branch only.
- No safety, firmware, or Panda bypass changes.
