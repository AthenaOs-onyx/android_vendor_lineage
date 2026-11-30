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
endif

# Filter out random types, so it'll reset to UNOFFICIAL
ifeq ($(filter RELEASE NIGHTLY SNAPSHOT EXPERIMENTAL,$(LINEAGE_BUILDTYPE)),)
    LINEAGE_BUILDTYPE := UNOFFICIAL
    LINEAGE_EXTRAVERSION :=
endif

ifeq ($(LINEAGE_BUILDTYPE), UNOFFICIAL)
    ifneq ($(TARGET_UNOFFICIAL_BUILD_ID),)
        LINEAGE_EXTRAVERSION := -$(TARGET_UNOFFICIAL_BUILD_ID)
    endif
endif

LINEAGE_VERSION_SUFFIX := $(LINEAGE_BUILD_DATE)-$(LINEAGE_BUILDTYPE)$(LINEAGE_EXTRAVERSION)-$(LINEAGE_BUILD)

# Internal version
LINEAGE_VERSION := $(PRODUCT_VERSION_MAJOR).$(PRODUCT_VERSION_MINOR)-$(LINEAGE_VERSION_SUFFIX)

# Display version
LINEAGE_DISPLAY_VERSION := $(PRODUCT_VERSION_MAJOR)-$(LINEAGE_VERSION_SUFFIX)

# ZeroOne version: the major release (Android version), and the name of the build and its zip,
# ZeroOne-v<major>-<date>-<device>-<buildtype>. LINEAGE_VERSION keeps LineageOS's format, which
# LineageOS's tools and recovery parse; the display version is ZeroOne's.
ZEROONE_VERSION := 17
ZEROONE_BUILD_VARIANT ?= Stable
ZEROONE_BUILD_VERSION := ZeroOne-v$(ZEROONE_VERSION)-$(LINEAGE_BUILD_DATE)-$(LINEAGE_BUILD)-$(LINEAGE_BUILDTYPE)$(LINEAGE_EXTRAVERSION)
LINEAGE_DISPLAY_VERSION := ZeroOne-v$(ZEROONE_VERSION)-$(LINEAGE_BUILD)

# ZeroOne version properties (ZeroOne's apps read these; sepolicy labels them custom_version_prop)
PRODUCT_PRODUCT_PROPERTIES += \
    ro.zeroone.version=$(ZEROONE_VERSION) \
    ro.zeroone.display.version=$(LINEAGE_DISPLAY_VERSION) \
    ro.zeroone.build.version=$(ZEROONE_BUILD_VERSION) \
    ro.zeroone.build.variant=$(ZEROONE_BUILD_VARIANT) \
    ro.zeroone.releasetype=$(LINEAGE_BUILDTYPE) \
    ro.zeroone.device=$(LINEAGE_BUILD)

# LineageOS version properties
PRODUCT_PRODUCT_PROPERTIES += \
    ro.lineage.version=$(LINEAGE_VERSION) \
    ro.lineage.display.version=$(LINEAGE_DISPLAY_VERSION) \
    ro.lineage.build.version=$(PRODUCT_VERSION_MAJOR).$(PRODUCT_VERSION_MINOR) \
    ro.lineage.releasetype=$(LINEAGE_BUILDTYPE)
