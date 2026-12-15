#!/usr/bin/env python3
"""
Pack a phone's UEFI (with the hook that starts the XNU loader) and an optional payload
into an Android boot image for `fastboot boot`.

  kernel = gzip(BootShim + UEFI FD + ["XNUP" container]) + DTB

The boot shim copies the FD to its base and the payload to PAYLOAD_BASE.

The UEFI pieces are taken from a Mu-Silicium tree built here (Mu-Silicium/, see uefi/README.md)
or, when there is none for this device, from devices/<device>/prebuilt/.

usage: mkxnuimg.py [-d DEVICE] [-p payload.bin] [-o out.img]
"""
import argparse, gzip, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MU = os.path.join(HERE, 'Mu-Silicium')
FD_BASE, FD_SIZE = 0x9FD00000, 0x200000
PAYLOAD_BASE, PAYLOAD_MAX = 0xF0000000, 0x04000000

ap = argparse.ArgumentParser()
ap.add_argument('-d', '--device', default='redwood', help="the device under devices/ whose UEFI is packed")
ap.add_argument('-p', '--payload')
ap.add_argument('-o', '--output', help="default: xnu-<device>.img")
ap.add_argument('--mode', default='RELEASE')
args = ap.parse_args()
if not args.output:
    args.output = os.path.join(HERE, f'xnu-{args.device}.img')
PREBUILT = os.path.join(HERE, 'devices', args.device, 'prebuilt')

fd_path = os.path.join(MU, f'Build/{args.device}Pkg/{args.mode}_CLANGPDB/FV/SILICIUM_UEFI.fd')
if not os.path.isfile(fd_path):     # a build of the other mode is still the phone's UEFI: say so and use it
    for mode in ('DEBUG', 'RELEASE'):
        other = os.path.join(MU, f'Build/{args.device}Pkg/{mode}_CLANGPDB/FV/SILICIUM_UEFI.fd')
        if mode != args.mode and os.path.isfile(other):
            print(f'mkxnuimg.py: no {args.mode} build of {args.device}; using the {mode} one')
            fd_path = other
            break
if os.path.isfile(fd_path):
    shim_dir = os.path.join(MU, 'BootShim')
    for f in ('BootShim.elf', 'BootShim.bin'):
        try: os.unlink(os.path.join(shim_dir, f))
        except FileNotFoundError: pass
    subprocess.check_call(['make', 'REQUIRES_KERNEL_HEADER=1', f'FD_BASE={FD_BASE:#x}', f'FD_SIZE={FD_SIZE:#x}',
                           f'PAYLOAD_BASE={PAYLOAD_BASE:#x}', 'CFLAGS=--target=aarch64-linux-gnu'],
                          cwd=shim_dir, stdout=subprocess.DEVNULL)
    parts = {'shim': os.path.join(shim_dir, 'BootShim.bin'), 'fd': fd_path,
             'dtb': os.path.join(MU, f'Resources/DTBs/{args.device}.dtb'), 'ramdisk': os.path.join(MU, 'Resources/ramdisk'),
             'mkbootimg': os.path.join(MU, 'Resources/Scripts/mkbootimg.py')}
else:
    parts = {'shim': os.path.join(PREBUILT, 'BootShim.bin'), 'fd': os.path.join(PREBUILT, 'SILICIUM_UEFI.fd'),
             'dtb': os.path.join(PREBUILT, 'device-tree.dtb'), 'ramdisk': os.path.join(PREBUILT, 'ramdisk'),
             'mkbootimg': os.path.join(PREBUILT, 'mkbootimg.py')}
    if not os.path.isfile(parts['dtb']):        # a port keeps the phone's own tree under its name
        parts['dtb'] = os.path.join(PREBUILT, f'{args.device}.dtb')
for name, path in parts.items():
    if not os.path.isfile(path):
        hint = ''
        if name == 'fd':
            hint = ("\n  The UEFI image is not in the repository: it carries the phone vendor's own drivers, which are not\n"
                    "  redistributed here. Build it from your own phone's firmware: uefi/README.md")
        sys.exit(f'mkxnuimg.py: {path} not found{hint}')
shim = open(parts['shim'], 'rb').read()
fd = open(parts['fd'], 'rb').read()
assert len(fd) == FD_SIZE, hex(len(fd))

# the boot image's header and offsets: the device's own, from Mu-Silicium's config for it when there is one
header_version, extra = '1', []
config = os.path.join(MU, f'Resources/Configs/{args.device}.toml')
if os.path.isfile(config):
    import tomllib
    with open(config, 'rb') as f:
        image = tomllib.load(f).get('boot_image', {})
    header_version = str(image.get('header_version', header_version))
    if header_version != '1' and image.get('pagesize'):
        extra += ['--pagesize', str(image['pagesize'])]

blob = shim + fd
if args.payload:
    data = open(args.payload, 'rb').read()
    # the payload file is a complete "XNUP" container (see xnuloader/mkpayload.py)
    assert data[:4] == b'XNUP' and len(data) <= PAYLOAD_MAX - 0x1000, 'bad or oversized payload'
    blob += data
    blob += b'\0' * (-len(blob) % 16)
    print(f'payload: {len(data)} bytes, bytesum={sum(data) & 0xffffffff:08x}')

dtb = open(parts['dtb'], 'rb').read()
kernel = args.output + '.kernel~'
open(kernel, 'wb').write(gzip.compress(blob, 6) + dtb)
try:
    subprocess.check_call([sys.executable, parts['mkbootimg'], '--kernel', kernel, '--ramdisk', parts['ramdisk'],
                           '--header_version', header_version, *extra, '-o', args.output])
finally:
    os.unlink(kernel)
print(f'{args.output}: {os.path.getsize(args.output)} bytes (shim {len(shim)}, uncompressed {len(blob)})')
