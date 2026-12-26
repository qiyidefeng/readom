#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The PW2 port's model selection and its low-memory/display facts, kept in step.

The PW3 stays the default everywhere; the PW2 shares the same source trees and
device directory, selected by PW3_KERNEL_MODEL=pw2. Each piece is written in a
different file -- profile JSON, kernel config fragment, device makefile, display
macro, generated bitmap header -- and a change to one that leaves another behind
is silent until a device fails a contract check or boots at the wrong geometry.
This test reads the files rather than building anything, so it runs on the host
before any build VM does.
"""
import ast
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

checks = 0
failures = []


def check(ok, what):
    global checks
    checks += 1
    if not ok:
        failures.append(what)


def text(relative):
    return (ROOT / relative).read_text()


def load_module(relative, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ints_in(block):
    return {key: int(value) for key, value in
            re.findall(r'#define PW3_START_([A-Z_]+) (\d+)', block)}


def main():
    model = load_module('boot/model.py', 'readom_model')
    check(model.selected({}) == 'pw3', 'PW3 is no longer the default model')
    check(model.selected({'PW3_KERNEL_MODEL': 'pw2'}) == 'pw2',
          'PW3_KERNEL_MODEL=pw2 does not select the PW2')
    try:
        model.selected({'PW3_KERNEL_MODEL': 'pw1'})
        check(False, 'an unknown kernel model was accepted')
    except SystemExit:
        check(True, '')

    profiles = {}
    for name, info in model.MODELS.items():
        path = ROOT / 'boot/profiles' / info['profile']
        check(path.is_file(), '%s profile missing: %s' % (name, info['profile']))
        profiles[name] = json.loads(path.read_text())
        check(profiles[name].get('model') == name,
              '%s profile says model %r' % (name, profiles[name].get('model')))
        check(model.load_model_profile(name) == profiles[name],
              'load_model_profile(%s) reads another profile' % name)
        for key in ('supported_zh', 'supported_en', 'cmdline_base', 'waveform_file',
                    'stock_kernel_release', 'stock_kernel_version', 'stock_functions',
                    'stock_files'):
            check(key in profiles[name], '%s profile has no %s' % (name, key))
        check(Path(info['kernel_source']).name.endswith('pw2' if info['pw2'] else 'android-core'),
              '%s kernel source path does not name its own tree: %s' % (name, info['kernel_source']))
    check(profiles['pw3']['waveform_file'] == 'firmware/image/epdc/pw3/waveform.pw3.gz',
          'PW3 waveform path changed')
    check(profiles['pw2']['waveform_file'] == 'firmware/image/epdc/pw2/waveform.pw2.gz',
          'PW2 waveform path is not its own')
    check(profiles['pw2']['stock_kernel_version'] == '#2 PREEMPT Fri Dec 3 04:41:57 UTC 2021',
          'PW2 stock kernel version changed')
    check(profiles['pw2']['ram'] == [['0x80000000', '0x10000000']],
          'PW2 RAM plan is not the 256 MB machine')
    check(profiles['pw2']['forbidden'] == [['0x88000000', '0x08000000']],
          'PW2 forbidden range is not the low 128 MB')
    check(profiles['pw2']['machine'] == profiles['pw3']['machine'] == 4091,
          'Wario machine id differs between profiles')
    check(profiles['pw2']['cmdline_base'] == profiles['pw3']['cmdline_base'],
          'PW2 stock command line unexpectedly differs from the shared Wario line')
    for name in ('pw3', 'pw2'):
        stock = profiles[name]['stock_files']
        for file in ('init', 'eips'):
            check(re.fullmatch(r'[0-9a-f]{64}', stock[file]['sha256']) is not None
                  and stock[file]['bytes'] > 0,
                  '%s %s stock file hash/size malformed' % (name, file))

    # The C device-data profiles and the JSON profiles must carry the same
    # device-specific strings, since the helper is built from one and the
    # handoff module from the other.
    c = text('boot/devicedata/devicedata.c')
    for name, symbol in (('pw3', 'dd_pw3_5_16_2_1_1'), ('pw2', 'dd_pw2_5_12_2_2')):
        m = re.search(r'const struct dd_profile %s = \{(.*?)\n\};' % symbol, c, re.S)
        check(m is not None, 'devicedata.c has no %s initializer' % symbol)
        if not m:
            continue
        strings = re.findall(r'^\s*"([^"]*)",\s*$', m.group(1), re.M)
        check(len(strings) == 7, '%s initializer has %d strings, expected 7' % (symbol, len(strings)))
        if len(strings) == 7:
            p = profiles[name]
            check(strings[0] == p['cmdline_base'], '%s C command line differs from its profile' % name)
            check(strings[4] == p['waveform_file'], '%s C waveform path differs from its profile' % name)
            check(strings[5] == p['stock_kernel_release'], '%s C kernel release differs' % name)
            check(strings[6] == p['stock_kernel_version'], '%s C kernel version differs' % name)

    # Kernel fragments: the build script and the fragment on disk select the
    # model's own source archive and cannot let its kernel call itself PW3's.
    kernel = text('tools/build-kernel.sh')
    check(re.search(r'^\s*pw2\).*KERNEL_LOCK=kernel_pw2', kernel, re.M) is not None,
          'build-kernel.sh pw2 does not select the kernel_pw2 source lock')
    check('/mnt/kernel-inputs/amazon-5.12.2.2/linux-3.0.35.tar.gz' in kernel,
          'build-kernel.sh pw2 does not use the 5.12.2.2 archive')
    lock = json.loads(text('source-lock.json'))
    check(lock['kernel_pw2']['member_sha256'] ==
          '35d5da19b02276a6e229a2e7ff1694197a6530109fccc25d52fff158089a41ab',
          'kernel_pw2 source lock hash changed')
    check(lock['kernel_pw2']['firmware'] == '5.12.2.2', 'kernel_pw2 firmware field changed')
    pw2_config = text('config/models/pw2.config')
    for want in ('CONFIG_ARCH_MMAP_RND_BITS=16',
                 'CONFIG_LAB126_ANDROID_ATH6KL_FIRMWARE=y',
                 'CONFIG_LAB126_ANDROID_EPDC_FIRMWARE_NAME="epdc/pw2/waveform.pw2.gz"',
                 'CONFIG_LOCALVERSION="-lab126-pw2-android81"'):
        check(want in pw2_config, 'config/models/pw2.config lacks ' + want)
    patch = text('patches/android-core/0404-epdc-pw2-panel-and-firmware-path.patch')
    for want in ('PANEL_MODE_E60_PINOT', 'vddh = 22000', 'LAB126_ANDROID_EPDC_FIRMWARE_NAME',
                 'epdc/pw3/waveform.wbf.gz'):
        check(want in patch, 'patch 0404 lacks ' + want)

    # The device half: panel contract, kernel release suffix and sleep paths.
    model_h = text('device/amazon/pw3/epdc/DeviceModel.h')
    if_m = re.search(r'#if READOM_MODEL_PW2(.*?)#else(.*?)#endif', model_h, re.S)
    check(if_m is not None, 'DeviceModel.h has no PW2/PW3 branch')
    if if_m:
        pw2_h, pw3_h = if_m.group(1), if_m.group(2)
        for want in ('READOM_PANEL_WIDTH 758', 'READOM_PANEL_HEIGHT 1024',
                     'READOM_PANEL_DPI 212', 'READOM_SLEEP_DIR "/system/usr/share/pw2"'):
            check(want in pw2_h, 'PW2 DeviceModel.h lacks ' + want)
        for want in ('READOM_PANEL_WIDTH 1072', 'READOM_PANEL_HEIGHT 1448',
                     'READOM_PANEL_DPI 300', 'READOM_SLEEP_DIR "/system/usr/share/pw3"'):
            check(want in pw3_h, 'PW3 DeviceModel.h lacks ' + want)
    preinit = text('device/amazon/pw3/preinit/PreInit.c')
    check('#if READOM_MODEL_PW2' in preinit and '"-pw2-android81"' in preinit
          and '"-pw3-android81"' in preinit,
          'PreInit.c does not select the kernel release suffix by model')
    sleep_mk = text('device/amazon/pw3/sleep/Android.mk')
    check('READOM_SLEEP_MODEL' in sleep_mk and 'READOM_SLEEP_DEST' in sleep_mk
          and '$(READOM_SLEEP_SRC)sleep-zh.pgm' in sleep_mk
          and '$(READOM_SLEEP_SRC)sleep-en.pgm' in sleep_mk
          and '$(READOM_SLEEP_SRC)/' not in sleep_mk,
          'sleep/Android.mk does not select the PW2/PW3 pictures cleanly')
    for lang in ('zh', 'en'):
        data = (ROOT / ('device/amazon/pw3/sleep/pw2/sleep-%s.pgm' % lang)).read_bytes()
        header = data.split(b'\n', 3)
        check(header[:3] == [b'P5', b'758 1024', b'255'] and
              len(data) == len(b'P5\n758 1024\n255\n') + 758 * 1024,
              'PW2 sleep-%s.pgm is not 758x1024 P5' % lang)
    for lang in ('zh', 'en'):
        data = (ROOT / ('device/amazon/pw3/sleep/sleep-%s.pgm' % lang)).read_bytes()
        check(data.split(b'\n', 3)[1] == b'1072 1448', 'PW3 sleep-%s.pgm changed size' % lang)

    # Generated start pictures: both headers use the shared C symbol names, and
    # each carries the panel it was laid out for.
    headers = {}
    for name, relative in (('pw3', 'boot/handoff-init/start-picture.h'),
                           ('pw2', 'boot/handoff-init/start-picture-pw2.h')):
        body = text(relative)
        vals = ints_in(body)
        headers[name] = vals
        check('static const uint8_t pw3_start_runs[]' in body,
              '%s does not use the shared run symbol' % relative)
        check(vals.get('PIXELS') == vals.get('W', 0) * vals.get('H', 0),
              '%s pixel count does not match its size' % relative)
        check('rasterised by Pillow' in body, '%s does not record its Pillow version' % relative)
    check(headers.get('pw2') == {'W': 668, 'H': 850, 'PIXELS': 668 * 850,
                                 'PANEL_W': 758, 'PANEL_H': 1024, 'TOP': 124},
          'PW2 start picture is not the 758x1024 layout: %r' % (headers.get('pw2'),))
    check(headers.get('pw3', {}).get('PANEL_W') == 1072 and
          headers.get('pw3', {}).get('PANEL_H') == 1448,
          'PW3 start picture panel changed')
    handoff = text('boot/handoff-init/pw3-handoff-init.c')
    for want in ('start-picture-pw2.h', '"/firmware/image/epdc/pw2/waveform.pw2.gz"',
                 '"3.0.35-lab126-pw2-android81"'):
        check(want in handoff, 'handoff init lacks ' + want)

    # Screen layout: parse the static LAYOUTS dict without importing Pillow.
    tree = ast.parse(text('installer/screens/render_screens.py'))
    layouts = {}
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == 'LAYOUTS' and isinstance(node.value, ast.Dict)):
            for key, value in zip(node.value.keys, node.value.values):
                if isinstance(value, ast.Call):
                    layouts[ast.literal_eval(key)] = {
                        kw.arg: ast.literal_eval(kw.value) for kw in value.keywords}
    check(set(layouts) == {'pw3', 'pw2'}, 'render_screens LAYOUTS is not pw3/pw2')
    if set(layouts) == {'pw3', 'pw2'}:
        check(layouts['pw3']['SCREEN_W'] == 1072 and layouts['pw3']['SCREEN_H'] == 1448,
              'PW3 screen layout changed size')
        check(layouts['pw2']['SCREEN_W'] == 758 and layouts['pw2']['SCREEN_H'] == 1024,
              'PW2 screen layout is not 758x1024')
        check(layouts['pw2']['REGION_W'] == headers['pw2']['W'] and
              layouts['pw2']['REGION_Y'] == headers['pw2']['TOP'],
              'PW2 screen region and handoff start picture disagree')

    # Low-memory adaptation: the PW2 gets the smaller heaps, lower heap ceiling,
    # half-size zram and an LMK floor, while the PW3 keeps its release values.
    mk = text('device/amazon/pw3/pw3.mk')
    pw2_mk = re.search(r'ifeq \(\$\(READOM_DEVICE_MODEL\),pw2\)(.*?)\nelse', mk, re.S)
    check(pw2_mk is not None, 'pw3.mk has no PW2 model block')
    if pw2_mk:
        block = pw2_mk.group(1)
        for want in ('READOM_HEAPSTARTSIZE := 4m', 'READOM_HEAPMINFREE := 1m',
                     'READOM_HEAPMAXFREE := 4m',
                     'READOM_HEAP_GROWTH_LIMIT := dalvik.vm.heapgrowthlimit=64m',
                     'READOM_HEAP_SIZE := dalvik.vm.heapsize=128m',
                     'READOM_LCD_DENSITY := 212', 'dalvik.vm.dex2oat-Xms=16m',
                     'dalvik.vm.dex2oat-Xmx=128m', 'READOM_AAPT_PREF_CONFIG := tvdpi'):
            check(want in block, 'PW2 product block lacks ' + want)
    check('PRODUCT_NAME := $(READOM_DEVICE_MODEL)' in mk and
          'PRODUCT_DEVICE := $(READOM_DEVICE_MODEL)' in mk,
          'pw3.mk product identity is not model-selected')
    check('fstab.pw2-swap' in text('device/amazon/pw3/initialization.mk'),
          'initialization.mk does not select the PW2 swap table')
    swap = text('device/amazon/pw3/rootdir/fstab.pw2-swap')
    check('zramsize=134217728' in swap and 'max_comp_streams=-1' in swap,
          'PW2 swap is not 128 MiB zram')
    check('zramsize=268435456' in text('device/amazon/pw3/rootdir/fstab.pw3-swap'),
          'PW3 swap size changed')
    overlay = text('device/amazon/pw3/overlay/frameworks/base/core/res/res/values/config.xml')
    found = re.search(r'name="config_lowMemoryKillerMinFreeKbytesAbsolute">(\d+)<', overlay)
    check(found is not None and int(found.group(1)) == 32768,
          'LMK absolute floor is not 32768 KiB')
    pw2_make = text('device/amazon/pw2/pw2.mk')
    check('READOM_DEVICE_MODEL := pw2' in pw2_make and
          'include device/amazon/pw3/pw3.mk' in pw2_make,
          'device/amazon/pw2/pw2.mk does not select the shared product as pw2')
    check('READOM_DEVICE_MODEL := pw2' in text('device/amazon/pw2/BoardConfig.mk'),
          'device/amazon/pw2/BoardConfig.mk does not select the shared board as pw2')

    # Build/export scripts choose the product directory and kernel component by
    # model instead of silently building or exporting PW3 under a PW2 name.
    build = text('tools/build-aosp-system.sh')
    for want in ('readom_model=${PW3_KERNEL_MODEL:-pw3}', 'lunch "${model}-$2"',
                 'out/target/product/${model}/module-info.json', 'device/amazon/pw2'):
        check(want in build, 'build-aosp-system.sh lacks ' + want)
    check('for device in pw3 pw2' in text('tools/prepare-aosp-device.sh'),
          'prepare-aosp-device.sh does not synchronize the PW2 overlay')
    job = text('tools/run-aosp-build-job.sh')
    check("model=${PW3_KERNEL_MODEL:-pw3}" in job and "'model':sys.argv[11]" in job
          and 'out/target/product/$model' in job,
          'run-aosp-build-job.sh does not record/build the selected model')
    export = text('tools/export-aosp-images.py')
    for want in ("model = job.get('model', 'pw3')",
                 "product = source / 'out/target/product' / model",
                 "'android-core-kernel-' + model", "manifest.get('model', 'pw3') != model",
                 "for device in ('pw3', 'pw2')"):
        check(want in export, 'export-aosp-images.py lacks ' + want)
    component = text('tools/kernel-hardware/export_component.py')
    check('35d5da19b02276a6e229a2e7ff1694197a6530109fccc25d52fff158089a41ab' in component
          and 'kernel_pw2' in component
          and "'epdc/pw2/waveform.pw2.gz'" in component,
          'kernel hardware exporter has no PW2 source/config/waveform')
    check('export.get(\'model\', \'pw3\')' in text('installer/build_payload.py'),
          'build_payload.py does not follow the export model')
    start = text('boot/handoff-init/make-start-picture.py')
    check("'pw2': HERE / 'start-picture-pw2.h'" in start and '--model' in start,
          'make-start-picture.py cannot be asked for the PW2')

    print('%d checks, %d failed' % (checks, len(failures)))
    for failure in failures:
        print('  FAIL ' + failure)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
