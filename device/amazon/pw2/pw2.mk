# Kindle Paperwhite 2 (6th generation, 2013, Pinot/wario).
# The device tree is shared with the PW3 build under device/amazon/pw3; the
# model variable selects the low-memory product properties, display geometry,
# sleep assets and kernel release suffix.
READOM_DEVICE_MODEL := pw2
include device/amazon/pw3/pw3.mk
