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
ZEROONE_BOOTANIMATION_STYLES ?= pulse orbit binary
ifeq ($(ZEROONE_BOOTANIMATION),true)
PRODUCT_PACKAGES += \
    zeroone_bootanimation \
    zeroone_bootanimation_dark \
    $(foreach s,$(ZEROONE_BOOTANIMATION_STYLES),zeroone_bootanimation_$(s) zeroone_bootanimation_$(s)_dark)
endif
