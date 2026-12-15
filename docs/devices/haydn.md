<!-- Made by tools/docs-gen.py from devices/haydn/device.conf. Do not edit: change that, then run tools/docs-gen.py. -->


# Redmi K40 Pro (`haydn`)

| | |
|---|---|
| Vendor | Xiaomi |
| SoC | `sm8350` |
| Configuration | `make haydn_defconfig` |
| Maintainer | mo |
| Repository | [`devices/haydn/`](https://github.com/oosexgang/hakios-xnu-kernel/tree/main/devices/haydn) |

## What works

| Part | State | |
|---|---|---|
| display | partly | UEFI's framebuffer, through the loader (not yet seen on the phone) |
| touch | no | the panel's controller is not identified yet |
| buttons | no | the common driver's pins are the reference phone's |
| cpu | no | SM8350's clock and rail registers differ from the reference SoC's |
| gpu | no | Adreno 660: hakios-metal knows one Adreno (0x06030500) and refuses others |
| storage | no | UFS: the common driver's PHY and gear settings are the reference phone's |
| audio | no | the ADSP firmware is the reference phone's |
| battery | no | the PMIC (PM8350 family) is not the reference phone's |
| wifi | no | the radio is a WCN6855, not the reference phone's WCN6750 |
| cellular | no | the modem firmware and the IPA layout are not this SoC's yet |

The state is what has been seen on this device, written down in `devices/haydn/device.conf`; a part the table does not name has not been looked at.
