# Third-Party Notices

The MIT license of this repository applies to its original Python scripts
and documentation. Third-party code retains its respective license.

## usbmuxd ZLP workaround

- Project: usbmuxd / libimobiledevice
- Repository: https://github.com/libimobiledevice/usbmuxd
- Pull request: https://github.com/libimobiledevice/usbmuxd/pull/292
- Related issue: https://github.com/dorssel/usbipd-win/issues/924
- Patch author: hamagharbi
- Original patch commit: 4afca63
- Tested base commit: 78a75a3
- Local tested commit: 44756db0903cafd5afb5cbf5729ad7040f2416b5
- Patch file: patches/usbmuxd-44756db-zlp-workaround.patch

### License

SPDX-License-Identifier: GPL-2.0-only OR GPL-3.0-only

The upstream project permits redistribution under either GNU GPL version 2
or GNU GPL version 3, at the recipient's option.

The original patch and its author attribution are preserved.

Affected upstream files:

- src/device.c
- src/usb.c
- src/usb.h

Original copyright notices remain applicable.

License texts:

- [GNU GPL v2](patches/COPYING.GPLv2)
- [GNU GPL v3](patches/COPYING.GPLv3)

The patch is not covered by this repository's MIT license.

## External dependencies

External projects and Python dependencies retain their respective licenses.
They are not bundled with this repository.

- https://github.com/libimobiledevice
- https://github.com/jkcoxson/netmuxd
- https://github.com/dorssel/usbipd-win
- https://github.com/pyca/cryptography
- https://github.com/python-cffi/cffi
- https://github.com/eliben/pycparser

See requirements.txt and docs/06_source_versions.md for version information.

This project is independent and is not affiliated with Apple Inc.
