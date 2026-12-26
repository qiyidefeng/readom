LOCAL_PATH := $(call my-dir)
READOM_SLEEP_MODEL := $(if $(filter pw2,$(READOM_DEVICE_MODEL)),pw2,pw3)
READOM_SLEEP_SRC := $(if $(filter pw2,$(READOM_DEVICE_MODEL)),pw2/,)
READOM_SLEEP_DEST := $(TARGET_OUT)/usr/share/$(READOM_SLEEP_MODEL)
# The sleep pictures (README.md). Modules rather than copied files, so that
# they are listed with their licence (the device's NOTICE) in the image. In
# /system/usr/share rather than /system/media, which the media scanner walks
# at every start.
include $(CLEAR_VARS)
LOCAL_MODULE := pw3-sleep-picture-zh
LOCAL_MODULE_CLASS := ETC
LOCAL_MODULE_STEM := sleep-zh.pgm
LOCAL_SRC_FILES := $(READOM_SLEEP_SRC)sleep-zh.pgm
LOCAL_MODULE_PATH := $(READOM_SLEEP_DEST)
include $(BUILD_PREBUILT)

include $(CLEAR_VARS)
LOCAL_MODULE := pw3-sleep-picture-en
LOCAL_MODULE_CLASS := ETC
LOCAL_MODULE_STEM := sleep-en.pgm
LOCAL_SRC_FILES := $(READOM_SLEEP_SRC)sleep-en.pgm
LOCAL_MODULE_PATH := $(READOM_SLEEP_DEST)
include $(BUILD_PREBUILT)

# The pieces of the line written on the picture (epdc/SleepText.h).
include $(CLEAR_VARS)
LOCAL_MODULE := pw3-sleep-glyphs
LOCAL_MODULE_CLASS := ETC
LOCAL_MODULE_STEM := sleep-glyphs.pgm
LOCAL_SRC_FILES := sleep-glyphs.pgm
LOCAL_MODULE_PATH := $(READOM_SLEEP_DEST)
LOCAL_REQUIRED_MODULES := pw3-sleep-glyphs-index
include $(BUILD_PREBUILT)

include $(CLEAR_VARS)
LOCAL_MODULE := pw3-sleep-glyphs-index
LOCAL_MODULE_CLASS := ETC
LOCAL_MODULE_STEM := sleep-glyphs.txt
LOCAL_SRC_FILES := sleep-glyphs.txt
LOCAL_MODULE_PATH := $(READOM_SLEEP_DEST)
include $(BUILD_PREBUILT)
