"""Userbot safety rules that are not environment settings (plain values, no I/O)."""

# Safety floor: even a driver who acknowledged the risk cannot set the interval below this (decision 48 makes the
# default safe and the limit adjustable; a floor only protects the driver's own account from a typo).
ABSOLUTE_MIN_INTERVAL_MINUTES = 5

TASHKENT_UTC_OFFSET_HOURS = 5  # "daily cap" counts the driver's local day (Uzbekistan has no DST)
