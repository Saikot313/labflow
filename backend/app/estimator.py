ALPHA = 0.3
MIN_SAMPLES = 3


def smoothed(durations):
    if not durations:
        return None
    value = durations[0]
    for d in durations[1:]:
        value = ALPHA * d + (1 - ALPHA) * value
    return value


def estimate_wait(durations, waiting, called_elapsed=None):
    avg = smoothed(durations)
    if avg is None:
        return None, None
    if len(durations) < MIN_SAMPLES:
        return avg, None
    remaining = max(avg - called_elapsed, 0.0) if called_elapsed is not None else 0.0
    return avg, waiting * avg + remaining