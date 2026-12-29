# Nav2Pilot support (placeholder / reminder)

Status: **not started**. This draft PR exists so the work is tracked on this fork.

## What Nav2Pilot is
[cristianku/nav2pilot](https://github.com/cristianku/nav2pilot) (Android, MIT) and
[cristianku/nav2pilot-ios](https://github.com/cristianku/nav2pilot-ios) (iOS beta) are phone apps. You
share a place from Google Maps and the app sends it to the comma device as a Nav Alpha destination. They are
not car-side code, so most of the work here is making sure the fork's device side accepts what they send.

## What already exists in this fork
- Nav Alpha (`selfdrive/navigation/navd.py`, from upstream comma) is in the base.
- `navd` reads `MAPBOX_TOKEN` from the environment. Without it, it asks comma's route service, which the
  Nav2Pilot author reports refuses devices without comma prime.

## Open questions / to do
- [ ] Confirm the destination the app sends reaches `navd` on this fork (the app calls comma's
      `set_destination` API with the comma account token, so the device must be online).
- [ ] Decide whether to support an own Mapbox token (a param instead of an env var) for no-prime devices.
- [ ] Check the Rivian build on the Comma 4 runs a version that includes Nav Alpha.
- [ ] Test end to end on the device. Nothing here has been run.
