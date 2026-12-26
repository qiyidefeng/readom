/* SPDX-License-Identifier: Apache-2.0 */
#pragma once
// The shared device code under device/amazon/pw3 serves both Kindles this port
// builds for. PW3 remains the default (no macro set, or 0); a PW2 build passes
// READOM_MODEL_PW2=1 from the module makefiles selected by READOM_DEVICE_MODEL.
#ifndef READOM_MODEL_PW2
#define READOM_MODEL_PW2 0
#endif

#if READOM_MODEL_PW2
// Kindle Paperwhite 2 (Pinot), 758x1024 at 212 ppi; density 1.325.
#define READOM_PANEL_WIDTH 758
#define READOM_PANEL_HEIGHT 1024
#define READOM_PANEL_DPI 212
#define READOM_SLEEP_DIR "/system/usr/share/pw2"
#else
// Kindle Paperwhite 3, 1072x1448 at 300 ppi; density 1.875.
#define READOM_PANEL_WIDTH 1072
#define READOM_PANEL_HEIGHT 1448
#define READOM_PANEL_DPI 300
#define READOM_SLEEP_DIR "/system/usr/share/pw3"
#endif
