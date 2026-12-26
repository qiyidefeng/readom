#!/bin/sh
# Name: PW2 Probe
# Collect stock Kindle Paperwhite 2 hardware metadata without changing the system.
# Writes only under /mnt/us/pw2-port-probe/. Serial numbers and MAC addresses are
# deliberately left out; the boot profile needs kernel geometry and device paths,
# not device identifiers.

set -eu

if [ ! -d /mnt/us/documents ] || [ ! -r /proc/version ]; then
    echo 'Run this on the connected Kindle, not on the computer.' >&2
    exit 1
fi

REPORT_DIR=/mnt/us/pw2-port-probe
mkdir -p "$REPORT_DIR"
if ! mkdir "$REPORT_DIR/.running" 2>/dev/null; then
    echo 'A hardware report is already being collected.'
    exit 0
fi
trap 'rmdir "$REPORT_DIR/.running" 2>/dev/null || true' 0 1 2 15

read_value() {
    value_path=$1
    if [ -r "$value_path" ] && [ ! -d "$value_path" ]; then
        printf '%s: ' "$value_path"
        cat "$value_path" 2>/dev/null || true
        printf '\n'
    fi
}

list_dir() {
    dir=$1
    [ -d "$dir" ] || return 0
    printf '\n[directory %s]\n' "$dir"
    ls -la "$dir" 2>/dev/null || true
}

atag_types() {
    tags=/proc/atags
    [ -r "$tags" ] || { echo '/proc/atags: unavailable'; return 0; }
    if ! command -v od >/dev/null 2>&1; then
        echo '/proc/atags: present, od unavailable'
        return 0
    fi
    # Print only each header's type and size. The payloads can contain device
    # identifiers and are deliberately not copied into the report.
    od -An -v -tu4 "$tags" 2>/dev/null | awk '
        { for (i = 1; i <= NF; i++) word[++n] = $i }
        END {
            i = 1
            while (i + 1 <= n) {
                size = word[i]
                type = word[i + 1]
                if (size == 0) { print "0x00000000 (terminator)"; break }
                if (size < 2) { print "invalid tag at word " i; break }
                printf "0x%08x size_words=%d\n", type, size
                i += size
            }
        }'
}

{
    printf 'PW2 stock hardware metadata probe v1\n'
    date -u 2>/dev/null || true
    printf 'uid: '; id -u 2>/dev/null || true
    uname -srm

    printf '\n[kernel]\n'
    cat /proc/version
    for version_file in /etc/prettyversion.txt /etc/version.txt; do
        if [ -r "$version_file" ]; then
            printf '%s: ' "$version_file"
            cat "$version_file"
            printf '\n'
        fi
    done

    printf '\n[cpu_without_identifiers]\n'
    grep -E '^(Processor|model name|CPU architecture|CPU part|CPU revision|Hardware|Revision|Features)[[:space:]]*:' /proc/cpuinfo || true

    printf '\n[memory]\n'
    grep -E '^(MemTotal|MemFree|Buffers|Cached|SwapTotal|SwapFree):' /proc/meminfo || true
    printf '\n[iomem]\n'
    cat /proc/iomem 2>/dev/null || echo '/proc/iomem: unavailable'

    printf '\n[cmdline]\n'
    cat /proc/cmdline 2>/dev/null || true
    printf '\n[atag_types]\n'
    atag_types

    printf '\n[board]\n'
    for board_file in /proc/board_id /proc/boardid /proc/idme/boardid /proc/idme/board_id \
                      /proc/idme/board /proc/idme/devicetype /proc/idme/bootmode; do
        read_value "$board_file"
    done
    for tree_file in /proc/device-tree/model /proc/device-tree/compatible; do
        if [ -r "$tree_file" ]; then
            printf '%s: ' "$tree_file"
            tr '\000' ' ' < "$tree_file"
            printf '\n'
        fi
    done

    printf '\n[mounts]\n'
    cat /proc/mounts 2>/dev/null || true
    printf '\n[free_space_kib]\n'
    df -k /mnt/us 2>/dev/null || true

    printf '\n[block_layout]\n'
    cat /proc/partitions
    for block in /sys/class/block/mmcblk0 /sys/class/block/mmcblk0p* /sys/class/block/mmcblk0boot*; do
        [ -d "$block" ] || continue
        for field in size start ro force_ro; do read_value "$block/$field"; done
    done

    printf '\n[framebuffer]\n'
    for field in name virtual_size bits_per_pixel rotate stride modes state; do
        read_value "/sys/class/graphics/fb0/$field"
    done
    if command -v fbset >/dev/null 2>&1; then
        fbset -i 2>/dev/null || true
    fi

    printf '\n[epdc_data_files]\n'
    for epdc_dir in /firmware/image/epdc /var/local/firmware/image/epdc /mnt/us/system/firmware/image/epdc; do
        if [ -d "$epdc_dir" ]; then
            find "$epdc_dir" -type f -exec ls -l {} \; 2>/dev/null || true
        fi
    done

    printf '\n[proc_eink]\n'
    read_value /proc/eink/waveform/source
    for eink_file in /proc/eink/panel/waveform/data /proc/eink/waveform/data; do
        if [ -r "$eink_file" ]; then
            printf '%s: ' "$eink_file"
            wc -c < "$eink_file" 2>/dev/null || true
        fi
    done

    printf '\n[i2c_devices]\n'
    for i2c_dir in /sys/bus/i2c/devices/*; do
        [ -d "$i2c_dir" ] || continue
        printf '%s name=' "${i2c_dir##*/}"
        cat "$i2c_dir/name" 2>/dev/null || printf '?'
        printf '\n'
    done

    printf '\n[backlight]\n'
    for lamp in /sys/class/backlight/*; do
        [ -d "$lamp" ] || continue
        for field in max_brightness brightness actual_brightness bl_power; do read_value "$lamp/$field"; done
    done

    printf '\n[input_without_identifiers]\n'
    if [ -r /proc/bus/input/devices ]; then
        grep -E '^(N: Name=|H: Handlers=|B: (EV|KEY|ABS|SW)=)' /proc/bus/input/devices || true
    fi

    printf '\n[loaded_modules]\n'
    awk '{print $1, $2, $3}' /proc/modules 2>/dev/null || true

    printf '\n[power_supply]\n'
    for supply in /sys/class/power_supply/*; do
        [ -d "$supply" ] || continue
        for field in type status present online capacity voltage_now current_now temp charge_full charge_now cycle_count; do
            read_value "$supply/$field"
        done
    done

    printf '\n[power_management]\n'
    for field in state pm_async wakeup_count; do read_value "/sys/power/$field"; done

    printf '\n[network_driver_without_addresses]\n'
    for netdev in /sys/class/net/wlan* /sys/class/net/eth*; do
        [ -d "$netdev" ] || continue
        read_value "$netdev/type"
        read_value "$netdev/operstate"
        readlink "$netdev/device/driver" 2>/dev/null || true
    done
    for wifi_dir in /opt/ar6k /etc/firmware; do
        list_dir "$wifi_dir"
    done
    for param in /sys/module/ath6kl_sdio/parameters/*; do
        if [ -r "$param" ]; then read_value "$param"; fi
    done

    printf '\n[usb_gadget]\n'
    for gadget in /sys/class/android_usb/*; do
        [ -d "$gadget" ] || continue
        for field in functions state enable; do read_value "$gadget/$field"; done
    done

    printf '\n[kernel_config]\n'
    if [ -r /proc/config.gz ]; then
        printf 'kernel_config=available\n'
        gzip -cd /proc/config.gz > "$REPORT_DIR/kernel.config"
    else
        printf 'kernel_config=unavailable\n'
    fi

    printf '\n[probe_complete]\n'
} > "$REPORT_DIR/report.txt.tmp"
mv "$REPORT_DIR/report.txt.tmp" "$REPORT_DIR/report.txt"
printf 'v1 complete\n' > "$REPORT_DIR/complete.txt"
echo 'Hardware report saved under pw2-port-probe. Reconnect USB and copy that folder off.'
