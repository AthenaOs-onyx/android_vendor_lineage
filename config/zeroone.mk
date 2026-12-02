#
# SPDX-FileCopyrightText: 2026 ZeroOne OS
# SPDX-License-Identifier: Apache-2.0
#
# ZeroOne OS on top of LineageOS: Google apps, the ZeroOne boot animations and the ZeroOne
# version properties (config/version.mk). Inherited from config/common.mk.

# Google apps (PixelOS's Pixel GMS, vendor/pixel/gms), the same package as the DerpFest-based
# ZeroOne so a dirty flash keeps every Google app and its data. WITH_GMS := false in the device
# makefile builds without them.
WITH_GMS ?= true
ifeq ($(WITH_GMS),true)
# Prebuilt Google apps are not dexpreopted (they bring their own odex where they need one)
DONT_DEXPREOPT_PREBUILTS := true
$(call inherit-product, vendor/pixel/gms/products/gms.mk)
PRODUCT_PACKAGES += \
    ZeroOneRemovePackages
endif

# ZeroOne Hub (packages/apps/ZeroOneHub): boot animation, Play Integrity, animations, credits
PRODUCT_PACKAGES += \
    ZeroOneHub

# Boot animation (bootanimation/zeroone). ZEROONE_BOOTANIMATION := false keeps LineageOS's.
# ZEROONE_BOOTANIMATION_STYLES lists the extra styles ZeroOne Hub offers; set it to a subset, or
# empty, in the device makefile to save space.
ZEROONE_BOOTANIMATION ?= true
ZEROONE_BOOTANIMATION_STYLES ?= prism bloom pulse
ifeq ($(ZEROONE_BOOTANIMATION),true)
PRODUCT_PACKAGES += \
    zeroone_bootanimation \
    zeroone_bootanimation_dark \
    $(foreach s,$(ZEROONE_BOOTANIMATION_STYLES),zeroone_bootanimation_$(s) zeroone_bootanimation_$(s)_dark)
endif

# Features: freeform windows (LMOFreeform, used by ZeroEngine floating apps), the lock screen
# clock faces (LMOSystemUIClock) and the UDFPS icons and animations
PRODUCT_PACKAGES += \
    LMOFreeform \
    LMOSystemUIClock \
    UdfpsAnimations \
    UdfpsIcons

# Cloax (app lock, hidden apps, per app sandbox) and the app lock screen it asks through
PRODUCT_PACKAGES += \
    AppLocker \
    Cloax

# Quick Tap (ColumbusService). TARGET_SUPPORTS_QUICK_TAP := false in the device makefile drops it.
ifneq ($(TARGET_SUPPORTS_QUICK_TAP),false)
PRODUCT_PACKAGES += \
    ColumbusService
endif

# Face unlock (ParanoidSense) where the device has no face unlock HAL of its own
TARGET_FACE_UNLOCK_SUPPORTED ?= $(TARGET_SUPPORTS_64_BIT_APPS)
TARGET_PROVIDES_FACE_UNLOCK_HAL ?= false
ifeq ($(TARGET_PROVIDES_FACE_UNLOCK_HAL),false)
ifeq ($(TARGET_FACE_UNLOCK_SUPPORTED),true)
PRODUCT_PACKAGES += \
    ParanoidSense
PRODUCT_SYSTEM_EXT_PROPERTIES += \
    ro.face.sense_service=true
PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/android.hardware.biometrics.face.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/android.hardware.biometrics.face.xml
endif
endif

# Window blurs (the blur settings, blurred heads-ups, shade and volume panel)
ifneq ($(TARGET_SUPPORTS_BLUR),false)
PRODUCT_PRODUCT_PROPERTIES += \
    ro.surface_flinger.supports_background_blur=1
endif
