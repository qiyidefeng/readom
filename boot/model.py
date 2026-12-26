# SPDX-License-Identifier: GPL-2.0-only
"""The build's selection of a Kindle model.

PW3 remains the default, because every document and command that existed
before the PW2 port names its directories without a model. The PW2 uses the
same source tree and build scripts with PW3_KERNEL_MODEL=pw2, its own profile,
kernel fragment, handoff firmware path and display geometry.
"""
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = {
    'pw3': {
        'profile': 'pw3-5.16.2.1.1.json',
        'kernel_source': '/home/builder/pw3-build/linux-android-core',
        'pw2': False,
    },
    'pw2': {
        'profile': 'pw2-5.12.2.2.json',
        'kernel_source': '/home/builder/pw3-build/linux-android-core-pw2',
        'pw2': True,
    },
}


def selected(environ=None):
    """The model chosen for this build, from PW3_KERNEL_MODEL (default pw3)."""
    name = (environ if environ is not None else os.environ).get('PW3_KERNEL_MODEL', 'pw3')
    if name not in MODELS:
        raise SystemExit('Unknown kernel model %r; choose one of %s'
                         % (name, ', '.join(sorted(MODELS))))
    return name


def profile_path(name=None):
    return HERE / 'profiles' / MODELS[name or selected()]['profile']


def load_profile(name=None):
    name = name or selected()
    return json.loads(profile_path(name).read_text())


def load_model_profile(name):
    """Profile JSON for a model recorded in a build receipt."""
    if name not in MODELS:
        raise SystemExit('Unknown model in build receipt: %r' % (name,))
    return load_profile(name)
