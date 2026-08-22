# K1 source and bring-up matrix

> Audit date: 2026-08-22
> Evidence scope: CHIP, BOARD, OPENVELA, and PLANNED
> Physical-board evidence: unavailable

## Evidence levels

| Level | Meaning in this project |
| --- | --- |
| E0 | Plan, hypothesis, or public example |
| E1 | K1 datasheet or official architecture specification |
| E2 | Official openvela contest material or official board documentation |
| E3 | Pinned SpacemiT U-Boot, OpenSBI, Linux, DTS, DTB, firmware configuration, or schematic |
| E4 | This project's physical-board log, readback, measurement, or repeated runtime test |

Only E3 facts may seed the first implementation. Final board claims require E4.

## Pinned sources

| Publisher and source | Revision | Local reference | Role |
| --- | --- | --- | --- |
| SpacemiT, K1 Datasheet | V7.1, 2026-07-14, SHA256 `18975DAEB9C036F6320A207FDDC7F184BD13E4945EF3C5E6F6AD304372E3BF89` | `E:\XIAZAI\小米\K1_datasheet_en.pdf` | CHIP capabilities and pin functions |
| openvela, `vendor_SpacemiT` | `e8912100adbd537e78c120fdabb9e81e2d08a33d` | `/home/fx0xm/work/k1-reference/vendor_SpacemiT` | Official contest K1 entry and declared adaptation status |
| SpacemiT, U-Boot 2022.10 | `1fa1ca64e9705a3650bcc7c21f6666949290830f` | `/home/fx0xm/work/k1-reference/sources/uboot-2022.10` | SPL, DDR, board DTS, storage, USB, and recovery facts |
| SpacemiT, OpenSBI | `fc02b891b17b8bdc1273a39f80aa374cd99ba9a2` | `/home/fx0xm/work/k1-reference/sources/opensbi` | Hart, privilege, PLIC, MSWI, UART8250, and SBI facts |
| SpacemiT, Linux 6.6 | `31c449aeaad8c7759bc983ca0e26946e5b6746dc` | `/home/fx0xm/work/k1-reference/sources/linux-6.6` | MMIO, IRQ, clocks, resets, power, and board peripherals |
| SpacemiT, Bianbu documentation | `375fb8d5d8e97c30a555e0d3e499ed652d0a8b2c` | `/home/fx0xm/work/k1-reference/sources/docs-bianbu` | 40-pin, image layout, fastboot, and recovery guidance |

The `vendor_SpacemiT` snapshot has no detected license file. Use it for attributed facts and links. Do not copy source or patches from unlicensed public contest work.

## Bring-up matrix

| Area | Current verified fact | Level | Missing fact | Implementation gate |
| --- | --- | --- | --- | --- |
| Execution core | K1 has two four-core X60 clusters; Cluster 0 contains IME capability | E1 | Actual boot hart and target cluster | Original boot log and organizer confirmation |
| Privilege | X60 supports M, S, and U modes | E1 | Entry privilege and delegation state | OpenSBI handoff evidence and CSR summary |
| Boot chain | Official images include bootinfo, FSBL, OpenSBI, U-Boot or EDK2, bootfs, and rootfs components | E3 | Actual board chain and openvela takeover point | Original boot log and official loading method |
| Image contract | Unknown | E0 | ELF, BIN, FIT, EFI, load address, entry, and packaging | Official command and reproducible loading log |
| DDR | Controller supports 64 MB to 16 GB; registration material states 8 GB | E1 plus PLANNED | Actual capacity, banks, reservations, and DMA reach | Runtime DTB, `bdinfo`, memory map, and stress test |
| UART0 | MMIO `0xD4017000`, range `0x100`, 32-bit access candidate | E3 | Runtime clock and connector voltage | Polling readback, baud measurement, and schematic |
| UART0 interrupt | PLIC source 42 | E3 | Trigger configuration and runtime route | Interrupt receive and counter test |
| CLINT | `0xE4000000`, range `0x10000`, eight-hart software and timer interrupt layout | E3 | Delegation and Sstc use | Tick and IPI runtime test |
| PLIC | `0xE0000000`, range `0x04000000`, 159 sources, priority maximum 7 | E3 | Active context mapping and trigger modes | Single-source claim and complete test |
| Timebase | Board DTS declares 24 MHz; OpenSBI K1 defconfig disables SBI TIME | E3 | Actual firmware extensions and timer owner | SBI probe plus timing-error measurement |
| SoC timers | Timer0 `0xD4014000`, 12.8 MHz, IRQ23; Timer1 `0xD4016000`, 12.8 MHz, IRQ26 | E3 | Register behavior, reset bits, and firmware ownership | Callback, overflow, and recovery tests |
| GPIO | 128 GPIO; system LED candidate GPIO96 | E1 and E3 | LED polarity, voltage, and safe 40-pin points | Schematic plus measured toggle and input tests |
| MFPR | 129 registers, base `0xD401E000`, stride 4 | E1 and E3 | Board-specific 40-pin mux and boot state | Schematic and register dump |
| Storage | DTS maps SDHCI0 to SD, SDHCI2 to eMMC, and enables QSPI | E3 | Recovery-safe write procedure and runtime ownership | Read-only enumeration before any write test |
| USB | Official DTS documents USB host relationships | E3 | Board connector routing and openvela host support | Enumeration and disconnect recovery |
| Network | Official Linux DTS documents Ethernet and Wi-Fi dependencies | E3 | openvela driver path and board configuration | Link, DHCP, traffic, and recovery tests |
| Camera | K1 has CSI and ISP capability | E1 | Board connector, sensor, clocks, resets, and openvela drivers | Keep optional; use USB UVC after static image |

## Mandatory stop conditions

Stop BOOT implementation when any of these remain unknown:

1. Execution hart or privilege level.
2. Loader owner, image format, load address, entry, or memory reservation.
3. Debug connector voltage or board pin routing.
4. Clock, reset, interrupt, pinmux, or power dependency for the active device.
5. A safe recovery path before destructive storage operations.

## Known conflicts and cautions

1. Static U-Boot and Linux DTS memory sizes do not establish the registered board's 8 GB capacity. U-Boot reads DDR density at runtime and can map memory above 2 GiB at `0x100000000` and above.
2. OpenSBI K1 defconfig disables SBI TIME. The system tick needs a verified CLINT, Sstc, or SoC timer route.
3. A U-Boot `k1-x.dtsi` SPI2 node-name address conflicts with its `reg` value. Do not use that instance until resolved from another official source or runtime DTB.
4. SoC pin capability does not prove a MUSE Pi Pro connector route or voltage.
5. Current openvela `vendor_SpacemiT` contains no buildable K1 BSP at the pinned revision.

## Physical-board upgrade plan

Upgrade static E3 facts to E4 by preserving:

1. Three complete cold-boot serial logs.
2. U-Boot and OpenSBI versions, `bdinfo`, environment, and runtime DTB.
3. Memory map, reserved regions, and boundary tests.
4. UART waveform or baud measurement and interrupt counts.
5. PLIC claim and complete statistics plus timer accuracy.
6. GPIO wiring, voltage, polarity, repeated toggles, and failure recovery.
7. Firmware, configuration, map, log, and SHA256 records.
