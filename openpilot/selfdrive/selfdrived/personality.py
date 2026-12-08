import threading


PERSONALITY_PARAM = "LongitudinalPersonality"


class DrivingPersonality:
  def __init__(self, value: int):
    self._value = value
    self._pending: int | None = None
    self._lock = threading.Lock()

  @property
  def value(self) -> int:
    with self._lock:
      return self._value

  def cycle(self) -> None:
    with self._lock:
      self._value = (self._value - 1) % 3
      self._pending = self._value

  def sync(self, params) -> None:
    # Only the persistence thread calls sync. Keep disk I/O outside the
    # lock so the control loop can process another input during a slow write.
    with self._lock:
      pending = self._pending
      self._pending = None

    if pending is not None:
      params.put(PERSONALITY_PARAM, pending, block=True)
      return

    persisted = params.get(PERSONALITY_PARAM, return_default=True)
    with self._lock:
      # A button press may have superseded the value during the read.
      if self._pending is None:
        self._value = persisted

  def run(self, params, stop_event: threading.Event) -> None:
    while not stop_event.is_set():
      self.sync(params)
      stop_event.wait(0.1)
