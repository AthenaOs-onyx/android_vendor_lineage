PRODUCT_VERSION_MAJOR = 24
PRODUCT_VERSION_MINOR = 0

ifeq ($(LINEAGE_VERSION_APPEND_TIME_OF_DAY),true)
    LINEAGE_BUILD_DATE := $(shell date -u +%Y%m%d_%H%M%S)
else
    LINEAGE_BUILD_DATE := $(shell date -u +%Y%m%d)
endif

# Set LINEAGE_BUILDTYPE from the env RELEASE_TYPE, for jenkins compat

ifndef LINEAGE_BUILDTYPE
    ifdef RELEASE_TYPE
        # Starting with "LINEAGE_" is optional
        RELEASE_TYPE := $(shell echo $(RELEASE_TYPE) | sed -e 's|^LINEAGE_||g')
        LINEAGE_BUILDTYPE := $(RELEASE_TYPE)
    endif

# Filter out random types, so it'll reset to UNOFFICIAL
ifeq ($(filter RELEASE NIGHTLY SNAPSHOT EXPERIMENTAL,$(LINEAGE_BUILDTYPE)),)
    LINEAGE_BUILDTYPE := UNOFFICIAL
    LINEAGE_EXTRAVERSION :=

ifeq ($(LINEAGE_BUILDTYPE), UNOFFICIAL)
    ifneq ($(TARGET_UNOFFICIAL_BUILD_ID),)
        LINEAGE_EXTRAVERSION := -$(TARGET_UNOFFICIAL_BUILD_ID)

LINEAGE_VERSION_SUFFIX := $(LINEAGE_BUILD_DATE)-$(LINEAGE_BUILDTYPE)$(LINEAGE_EXTRAVERSION)-$(LINEAGE_BUILD)

# Internal version
LINEAGE_VERSION := $(PRODUCT_VERSION_MAJOR).$(PRODUCT_VERSION_MINOR)-$(LINEAGE_VERSION_SUFFIX)

# Display version
LINEAGE_DISPLAY_VERSION := $(PRODUCT_VERSION_MAJOR)-$(LINEAGE_VERSION_SUFFIX)
# Increase ZeroOne Version with each major release.
ZEROONE_VERSION := 17
DERPFEST_VERSION := $(ZEROONE_VERSION)

ZEROONE_BUILD_DATE := $(shell date -u +%Y%m%d)
DERPFEST_BUILD_DATE := $(ZEROONE_BUILD_DATE)

# Allow ZEROONE_BUILD_TYPE / DERPFEST_BUILD_TYPE from the environment, default to Community
ifdef ZEROONE_BUILD_TYPE
  DERPFEST_BUILD_TYPE := $(strip $(ZEROONE_BUILD_TYPE))
else ifdef DERPFEST_BUILD_TYPE
  DERPFEST_BUILD_TYPE := $(strip $(DERPFEST_BUILD_TYPE))
  DERPFEST_BUILD_TYPE := Community

# Build variant
ifeq ($(DERPFEST_BETA),false)
    DERPFEST_BUILD_VARIANT = Beta
    DERPFEST_BUILD_VARIANT = Stable

# Internal version
LINEAGE_VERSION := ZeroOne-v$(ZEROONE_VERSION)-$(shell date +%Y%m%d)-$(LINEAGE_BUILD)-$(DERPFEST_BUILD_TYPE)-$(DERPFEST_BUILD_VARIANT)

# Display version
LINEAGE_DISPLAY_VERSION := ZeroOne-v$(ZEROONE_VERSION)-$(LINEAGE_BUILD)

# ZeroOne version: a rolling release. The version is the Android version (17, not LineageOS's 24)
# and stays so for the whole Android release, with no minor numbers (no 17.1, 17.2): a build is
# told apart by its date. ZeroOne-v<version>-<date>-<device>-<buildtype> is also the zip's name.
# LINEAGE_VERSION keeps LineageOS's format, which LineageOS's tools parse; the display version is
# ZeroOne's.
ZEROONE_BUILD_VARIANT ?= Stable
ZEROONE_BUILD_VERSION := ZeroOne-v$(ZEROONE_VERSION)-$(LINEAGE_BUILD_DATE)-$(LINEAGE_BUILD)-$(LINEAGE_BUILDTYPE)$(LINEAGE_EXTRAVERSION)
LINEAGE_DISPLAY_VERSION := $(ZEROONE_VERSION)-$(LINEAGE_BUILD_DATE)

# ZeroOne version properties (ZeroOne's apps read these; sepolicy labels them custom_version_prop)
PRODUCT_PRODUCT_PROPERTIES += \
    ro.lineage.version=$(LINEAGE_VERSION) \
    ro.zeroone.version=$(ZEROONE_VERSION) \
    ro.zeroone.display.version=$(LINEAGE_DISPLAY_VERSION) \
    ro.zeroone.build.version=$(ZEROONE_BUILD_VERSION) \
    ro.zeroone.build.variant=$(ZEROONE_BUILD_VARIANT) \
    ro.zeroone.releasetype=$(LINEAGE_BUILDTYPE) \
    ro.zeroone.device=$(LINEAGE_BUILD)

# LineageOS version properties
    ro.lineage.display.version=$(LINEAGE_DISPLAY_VERSION) \
    ro.lineage.build.version=$(PRODUCT_VERSION_MAJOR).$(PRODUCT_VERSION_MINOR) \
    ro.lineage.releasetype=$(LINEAGE_BUILDTYPE)
# DerpFest version properties
# ZeroOne version properties (with ro.derpfest.* retained for upstream compatibility)
    ro.zeroone.build.version=$(LINEAGE_VERSION) \
    ro.zeroone.build.variant=$(DERPFEST_BUILD_VARIANT) \
    ro.zeroone.releasetype=$(DERPFEST_BUILD_TYPE) \
    ro.derpfest.version=$(DERPFEST_VERSION) \
    ro.derpfest.display.version=$(LINEAGE_DISPLAY_VERSION) \
    ro.derpfest.build.version=$(LINEAGE_VERSION) \
    ro.derpfest.build.variant=$(DERPFEST_BUILD_VARIANT) \
    ro.derpfest.releasetype=$(DERPFEST_BUILD_TYPE)
