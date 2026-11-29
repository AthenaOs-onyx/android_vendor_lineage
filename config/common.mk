# Allow vendor/extra to override any property by setting it first
$(call inherit-product-if-exists, vendor/extra/product.mk)
$(call inherit-product-if-exists, vendor/lineage/config/derpfest.mk)

# ZeroOne OS: Google apps and boot animations (config/zeroone.mk)
$(call inherit-product, vendor/lineage/config/zeroone.mk)

# Exclude repos from bp scanning
PRODUCT_SOURCE_ROOT_DIRS += -kernel/platform
PRODUCT_SOURCE_ROOT_DIRS += -prebuilts/misc/protobuf_vendorcompat

# Allow vendor prebuilt repos to exclude themselves from bp scanning
-include $(sort $(wildcard vendor/*/*/exclude-bp.mk))

PRODUCT_BRAND ?= LineageOS
PRODUCT_BRAND ?= DerpFest

# Call recording
TARGET_CALL_RECORDING_SUPPORTED ?= true
ifneq ($(TARGET_CALL_RECORDING_SUPPORTED),false)
PRODUCT_COPY_FILES += \
    vendor/lineage/config/permissions/com.google.android.apps.dialer.call_recording_audio.features.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/com.google.android.apps.dialer.call_recording_audio.features.xml
endif

ifeq ($(PRODUCT_GMS_CLIENTID_BASE),)
PRODUCT_PRODUCT_PROPERTIES += \
    ro.com.google.clientidbase=android-google
else
    ro.com.google.clientidbase=$(PRODUCT_GMS_CLIENTID_BASE)

ifeq ($(PRODUCT_IS_ATV),true)
ifeq ($(PRODUCT_ATV_CLIENTID_BASE),)
    ro.oem.key1=ATV00100020
    ro.oem.key1=$(PRODUCT_ATV_CLIENTID_BASE)


ifeq ($(TARGET_BUILD_VARIANT),eng)
# Disable ADB authentication
PRODUCT_SYSTEM_EXT_PROPERTIES += ro.adb.secure=0
ifdef WITH_ADB_INSECURE
# Forcebly disable ADB authentication
# Enable ADB authentication
PRODUCT_SYSTEM_EXT_PROPERTIES += ro.adb.secure=1

# Set ro.debuggable=0 for userdebug
PRODUCT_NOT_DEBUGGABLE_IN_USERDEBUG := true

# Disable extra StrictMode features on all non-engineering builds
PRODUCT_PRODUCT_PROPERTIES += persist.sys.strictmode.disable=true

# Backup Tool
    vendor/lineage/prebuilt/common/bin/backuptool.sh:install/bin/backuptool.sh \
    vendor/lineage/prebuilt/common/bin/backuptool.functions:install/bin/backuptool.functions

PRODUCT_PACKAGES += \
    50-lineage.sh

PRODUCT_ARTIFACT_PATH_REQUIREMENT_ALLOWED_LIST += \
    system/addon.d/50-lineage.sh

ifneq ($(strip $(AB_OTA_PARTITIONS) $(AB_OTA_POSTINSTALL_CONFIG)),)
PRODUCT_SYSTEM_EXT_PROPERTIES += persist.sys.usb.config=adb
# Forcebly disable ADB authentication
# Enable ADB authentication
PRODUCT_SYSTEM_EXT_PROPERTIES += persist.sys.usb.config=none

# Set ro.debuggable=0 for userdebug

# Disable extra StrictMode features on all non-engineering builds

# Backup Tool
ifneq ($(TARGET_EXCLUDE_BACKUPTOOL),true)

    vendor/lineage/prebuilt/common/bin/backuptool_ab.sh:$(TARGET_COPY_OUT_SYSTEM)/bin/backuptool_ab.sh \
    vendor/lineage/prebuilt/common/bin/backuptool_ab.functions:$(TARGET_COPY_OUT_SYSTEM)/bin/backuptool_ab.functions \
    vendor/lineage/prebuilt/common/bin/backuptool_postinstall.sh:$(TARGET_COPY_OUT_SYSTEM)/bin/backuptool_postinstall.sh

    system/bin/backuptool_ab.sh \
    system/bin/backuptool_ab.functions \
    system/bin/backuptool_postinstall.sh

ifneq ($(TARGET_BUILD_VARIANT),user)
    ro.ota.allow_downgrade=true

# Lineage-specific broadcast actions whitelist
    vendor/lineage/config/permissions/lineage-sysconfig.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/sysconfig/lineage-sysconfig.xml

# Lineage-specific init rc file
    vendor/lineage/prebuilt/common/etc/init/init.lineage-system_ext.rc:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/init/init.lineage-system_ext.rc

# our sysconfig
PRODUCT_COPY_FILES += \
    vendor/lineage/config/permissions/derpfest-sysconfig.xml:$(TARGET_COPY_OUT_SYSTEM)/etc/sysconfig/derpfest-sysconfig.xml

# Enable SIP+VoIP on all targets
    frameworks/native/data/etc/android.software.sip.voip.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/android.software.sip.voip.xml

# Enable wireless Xbox 360 controller support
    frameworks/base/data/keyboards/Vendor_045e_Product_028e.kl:$(TARGET_COPY_OUT_PRODUCT)/usr/keylayout/Vendor_045e_Product_0719.kl

# Component overrides
    lineage-component-overrides.xml

# This is Lineage!
    vendor/lineage/config/permissions/org.lineageos.android.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/org.lineageos.android.xml

# Enforce privapp-permissions whitelist
    ro.control_privapp_permissions=enforce

# Lineage-specific broadcast actions whitelist

# Lineage-specific init rc file

# Enable SIP+VoIP on all targets

# Enable wireless Xbox 360 controller support

# Component overrides

# This is Lineage!

# Enforce privapp-permissions whitelist
    ro.control_privapp_permissions?=enforce

# Lineage SDK
include vendor/lineage/config/lineage_sdk_common.mk

# Do not include art debug targets
PRODUCT_ART_TARGET_INCLUDE_DEBUG_BUILD := false
PRODUCT_MINIMIZE_JAVA_DEBUG_INFO := true
PRODUCT_SYSTEM_SERVER_DEBUG_INFO := false
WITH_DEXPREOPT_DEBUG_INFO := false

# Strip the local variable table and the local variable type table to reduce
# the size of the system image. This has no bearing on stack traces, but will
# leave less information available via JDWP.

# Enable whole-program R8 Java optimizations for SystemUI and system_server,
# but also allow explicit overriding for testing and development.
SYSTEM_OPTIMIZE_JAVA ?= true
SYSTEMUI_OPTIMIZE_JAVA ?= true

# Disable vendor restrictions
PRODUCT_RESTRICT_VENDOR_FILES := false

# Boot animation.
# DERP_BOOTANIMATION selects which animation is installed:
#   default  ZeroOne Monet light and dark animations (the default)
#   legacy   the previous animation for both theme files
#   none     nothing from this tree
# USE_LEGACY_BOOTANIMATION := true still selects legacy when
# DERP_BOOTANIMATION is left unset. Set either variable in the device makefile.
DERP_BOOTANIMATION := $(strip $(DERP_BOOTANIMATION))
ifeq ($(DERP_BOOTANIMATION),)
  ifneq ($(filter true,$(USE_LEGACY_BOOTANIMATION)),)
    DERP_BOOTANIMATION := legacy
  else
    DERP_BOOTANIMATION := default
  endif
endif
ifeq ($(filter default legacy none,$(DERP_BOOTANIMATION)),)
  $(error DERP_BOOTANIMATION must be default, legacy, or none, not "$(DERP_BOOTANIMATION)")
endif
ifneq ($(DERP_BOOTANIMATION),none)
PRODUCT_PACKAGES += \
    derp_bootanimation \
    derp_bootanimation_dark
endif

# Extra boot animation styles picked in ZeroOne Customizations (installed as
# /product/media/bootanimation-<style>[-dark].zip). They come with the
# default animation; set ZEROONE_BOOTANIMATION_STYLES in the device makefile
# to a subset, or to empty, to save space.
ZEROONE_BOOTANIMATION_STYLES ?= pulse orbit binary
ifeq ($(DERP_BOOTANIMATION),default)
PRODUCT_PACKAGES += \
    $(foreach s,$(ZEROONE_BOOTANIMATION_STYLES),zeroone_bootanimation_$(s) zeroone_bootanimation_$(s)_dark)
endif

ifneq ($(TARGET_DISABLE_EPPE),true)
# Require all requested packages to exist
$(call enforce-product-packages-exist-internal,$(lastword $(_include_stack)),product_manifest.xml rild Calendar android.hidl.memory@1.0-impl.vendor vndk_apex_snapshot_package)

# Bootanimation: ZeroOne's (config/zeroone.mk) unless the device sets ZEROONE_BOOTANIMATION := false
TARGET_SCREEN_WIDTH ?= 1080
TARGET_SCREEN_HEIGHT ?= 1920
ifeq ($(ZEROONE_BOOTANIMATION),false)
    bootanimation.zip \
    bootanimation-dark.zip

# Lineage interfaces

# Lineage interfaces
    framework_compatibility_matrix.lineage.xml

# Lineage packages
ifeq ($(PRODUCT_IS_ATV),)
    ExactCalculator \
    Jelly

ifeq ($(PRODUCT_IS_AUTOMOTIVE),)
    LineageParts \
    LineageSetupWizard

    LineageSettingsProvider \
    Updater

    vendor/lineage/prebuilt/common/etc/init/init.lineage-updater.rc:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/init/init.lineage-updater.rc

# Config
    SimpleDeviceConfig \
    SimpleSettingsConfig

# Extra tools in Lineage

    DerpFest-Parts

    DerpFest-SettingsProvider \

    vendor/lineage/prebuilt/common/etc/init/init.derpfest-updater.rc:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/init/init.derpfest-updater.rc

# Config

# Pixel compatibility resources
    vendor/lineage/config/permissions/privapp-permissions-lineagehw.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/privapp-permissions-lineagehw.xml \
    vendor/lineage/config/permissions/privapp-permissions-ambientindication.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/privapp-permissions-ambientindication.xml \
    vendor/lineage/prebuilt/common/etc/sysconfig/pixel_2016_exclusive.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/sysconfig/pixel_2016_exclusive.xml

PRODUCT_PACKAGE_OVERLAYS += \
    vendor/lineage/overlay/device-config

# Extra tools in Lineage
    bash \
    curl \
    getcap \
    htop \
    nano \
    setcap \
    vim

    nano_recovery


    system/bin/curl \
    system/bin/getcap \
    system/bin/setcap \
    system/%/libzstd.so

# fastbootd
ifneq ($(TARGET_DISABLE_FASTBOOTD),true)
    fastbootd

# Filesystems tools

# Filesystems tools
    fsck.ntfs \
    mkfs.ntfs \
    mount.ntfs

    system/bin/fsck.ntfs \
    system/bin/mkfs.ntfs \
    system/bin/mount.ntfs \
    system/%/libfuse-lite.so \
    system/%/libntfs-3g.so

# FRP
    vendor/lineage/prebuilt/common/bin/wipe-frp.sh:$(TARGET_COPY_OUT_RECOVERY)/root/system/bin/wipe-frp

# Openssh

# Openssh
    scp \
    sftp \
    ssh \
    sshd \
    sshd_config \
    ssh-keygen \
    start-ssh

    vendor/lineage/prebuilt/common/etc/init/init.openssh.rc:$(TARGET_COPY_OUT_PRODUCT)/etc/init/init.openssh.rc

# Overlay
    FrameworkOverlayCustom \

# Overlay
    GoogleDialerOverlayCustom \
    SettingsOverlayCustom

# OverlayFS
PRODUCT_PACKAGES_DEBUG += \
    disable-overlays

# rsync
    rsync

# Storage manager
    ro.storage_manager.enabled=true

# These packages are excluded from user builds
    procmem

    system/bin/procmem

# Root
    adb_root
ifeq ($(WITH_SU),true)
    su

    system/xbin/su

# Storage manager

# These packages are excluded from user builds


ifneq ($(filter %_cheeseburger %_dumpling %_nairo %_alioth,$(TARGET_PRODUCT)),)
PRODUCT_PACKAGES += DerpFestRemovePackages

# Root


# SystemUI
PRODUCT_DEXPREOPT_SPEED_APPS += \
    CarSystemUI \
    SystemUI

    dalvik.vm.systemuicompilerfilter=speed

ifeq ($(TARGET_BUILD_VARIANT),userdebug)
    debug.sf.enable_transaction_tracing=false

# SetupWizard
    Launcher3QuickStep \
    Settings \



# SetupWizard
    setupwizard.theme=glif_expressive \
    setupwizard.feature.day_night_mode_enabled=true

PRODUCT_ENFORCE_RRO_EXCLUDED_OVERLAYS += vendor/lineage/overlay/no-rro
# ZeroOne's names for the strings that name LineageOS (overlay/zeroone, generated by
# tools/gen_zeroone_branding.py), listed first so they win over overlay/common and crowdin.
    vendor/lineage/overlay/zeroone \
    vendor/lineage/overlay/common \
    vendor/lineage/overlay/no-rro

    DocumentsUIOverlay \
    LineageFrameworksOverlay \
    NetworkStackOverlay \
    PermissionControllerOverlay

# Translations
CUSTOM_LOCALES += \
    ast_ES \
    ckb_IQ \
    ckb_IR \
    gd_GB \
    cy_GB \
    fur_IT \
    nn_NO

PRODUCT_ENFORCE_RRO_EXCLUDED_OVERLAYS += vendor/crowdin/overlay
PRODUCT_PACKAGE_OVERLAYS += vendor/crowdin/overlay

PRODUCT_EXTRA_RECOVERY_KEYS += \
    vendor/lineage/build/target/product/security/lineage

# On-device notification summaries (arm64 only)
TARGET_SUPPORTS_NOTIFICATION_SUMMARIES ?= false
ifeq ($(TARGET_SUPPORTS_NOTIFICATION_SUMMARIES),true)
ifneq ($(TARGET_SUPPORTS_64_BIT_APPS),true)
$(error DerpSummarizer requires TARGET_SUPPORTS_64_BIT_APPS)
endif
PRODUCT_PACKAGES += \
    DerpSummarizer \
    DerpNotificationAssistantOverlay
endif

include vendor/lineage/config/version.mk

-include vendor/lineage-priv/keys/keys.mk

-include $(WORKSPACE)/build_env/image-auto-bits.mk
-include vendor/lineage/config/partner_gms.mk
