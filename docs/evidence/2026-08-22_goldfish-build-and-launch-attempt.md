# Goldfish build and NSH validation

## Conclusion

The official Goldfish ARM64 CMake target built successfully. The first emulator launch stopped because `libpulse.so.0` was missing. After installing Ubuntu package `libpulse0`, a recorded retry booted openvela, reached the genuine Goldfish NSH prompt, completed the minimum command set, and shut down cleanly.

## Scope and stage

* Stage: `PREP`
* Evidence level: `E3`
* Scope: `MEASURED`
* Build verdict: `PASS`
* Emulator verdict: `PASS`
* Headless launch verdict: `PASS`
* Manual IPv4 and QEMU NAT verdict: `PASS`
* DNS resolution verdict: `FAIL`

This record covers the command output pasted by the participant and the raw terminal transcript archived on 2026-08-22. It proves a host Goldfish simulator baseline only. It does not prove K1 board execution.

## Environment

* Distribution: Ubuntu 22.04 under WSL2
* Workspace: `/home/fx0xm/work/openvela-contest`
* Target: `vendor/openvela/boards/vela/configs/goldfish-arm64-v8a-ap/`
* Build output: `cmake_out/vela_goldfish-arm64-v8a-ap/`

## Commands

```bash
cd ~/work/openvela-contest
./build.sh vendor/openvela/boards/vela/configs/goldfish-arm64-v8a-ap/ \
  --cmake -j$(nproc)
./emulator.sh cmake_out/vela_goldfish-arm64-v8a-ap/
```

## Observed build result

The build completed all 50 reported steps and printed:

```text
#### build completed successfully (29 seconds) ####
```

## Observed launch failure

The emulator command reached the packaged AArch64 QEMU executable and then stopped with:

```text
qemu-system-aarch64: error while loading shared libraries: libpulse.so.0: cannot open shared object file: No such file or directory
```

The shell prompt returned immediately to Ubuntu. Commands entered afterward, including `help`, `uname -a`, `ps`, `free`, `mount`, and `ifconfig`, ran in the WSL Ubuntu Bash environment. Their output is host evidence and must not be presented as NSH evidence.

## Dependency closure and successful retry

The missing library was installed from the Ubuntu 22.04 repository:

```bash
sudo apt install -y libpulse0
dpkg -s libpulse0 | grep Status
ldconfig -p | grep libpulse.so.0
```

The package status was `install ok installed`, and the loader resolved `libpulse.so.0` from `/lib/x86_64-linux-gnu/libpulse.so.0`.

The retry reached:

```text
NuttShell (NSH)
goldfish-armv8a-ap>
```

The following commands completed at the genuine NSH prompt:

| Command | Observed result |
| --- | --- |
| `help` | Listed NSH commands and built-in applications |
| `uname -a` | Reported NuttX, ARM64 AP, commit prefix `dd92bcf4257`, and build time |
| `ps` | Listed idle, work queues, NSH, service manager, ADB, media, and telnet tasks |
| `free` | Reported binder and user-memory heaps |
| `mount` | Listed `/bin`, `/data`, `/etc`, `/host`, `/proc`, `/system`, and `/tmp` |
| `date` | Returned a valid simulated date |
| `uptime` | Returned a valid uptime and load average |
| `ifconfig` | Reported loopback running and `eth0` present but down |

After `exit`, the emulator waited up to 20 seconds for graceful shutdown, discarded changed runtime state, and returned to the Ubuntu shell.

## Artifacts and hashes

| Artifact | SHA256 |
| --- | --- |
| `cmake_out/vela_goldfish-arm64-v8a-ap/nuttx.bin` | `2f3934efdc57a00bf5b4ba878382a05cd5a66193b32dd9c4a63ecae37b6e59ee` |
| `cmake_out/vela_goldfish-arm64-v8a-ap/vela_ap.bin` | `c89d74b07813309636a165ae7b5f40c2a00dcd087b2bc577d03e76a5d6f9713e` |
| `cmake_out/vela_goldfish-arm64-v8a-ap/.config` | `f46bde188a4b6d75505e581383c2b619630445c55821bc9dda5b692d51451f47` |
| `docs/evidence/raw/2026-08-22_goldfish-nsh-session.log` | `9f4ea3b581eca878623717e98e1e891074f65f5c4c99e6ee637bcf498d619e1c` |
| `docs/evidence/raw/2026-08-22_goldfish-network-session.log` | `ade7cb73d10996b1b1a63b49a6b6af034248e6a7e5b5a9734fee7864f76e8e41` |

## Additional observations and open warnings

* The build command printed an early `grep` warning for a malformed path fragment, then selected the expected Goldfish configuration and completed successfully.
* Ubuntu did not have the legacy `ifconfig` command. Future host checks can use `ip addr`; installing `net-tools` is optional.
* The YOLO virtual environment was later activated inside Ubuntu and reported Python 3.10.12, OpenCV 5.0.0, and NumPy 2.2.6.
* The emulator reported non-fatal warnings for data-partition resize, Vulkan initialization, KVM access, ADB connection, and an early mount attempt.
* `uname -a` embedded `dd92bcf4257-dirty`. A later check showed NuttX HEAD `dd92bcf425738734d1b8aed09c2bd4dbe3f2e438`, a clean `git status`, and clean `git describe --always --dirty` output `dd92bcf4257`. A clean rebuild is required to determine whether the suffix was historical build-state metadata.
* The first network attempt left `eth0` down with no IP address. A later headless run manually configured `eth0` as `10.0.2.15/24`, gateway `10.0.2.2`, and DNS `10.0.2.3`.

## Headless network validation

The simulator was relaunched without a graphical window or host audio:

```bash
cd ~/work/openvela-contest
./emulator.sh \
  cmake_out/vela_goldfish-arm64-v8a-ap/ \
  -no-window \
  -no-audio
```

The packaged emulator selected `qemu-system-aarch64-headless` and reached the
genuine NSH prompt. Manual network setup completed with:

```text
ifconfig eth0 10.0.2.15 gateway 10.0.2.2 netmask 255.255.255.0 dns 10.0.2.3
ifup eth0
```

Observed results:

| Check | Verdict | Evidence |
| --- | --- | --- |
| Headless launch | `PASS` | NSH prompt reached without a WSLg window |
| VirtIO Ethernet device | `PASS` | `eth0`, MAC `52:54:00:12:34:56` |
| Manual IPv4 configuration | `PASS` | `10.0.2.15`, gateway `10.0.2.2`, mask `255.255.255.0` |
| QEMU user-network gateway | `PASS` | `ping 10.0.2.2`, 10 of 10 replies |
| Public IPv4 reachability | `PASS` | `ping 8.8.8.8`, 10 of 10 replies |
| DNS resolution | `FAIL` | `nslookup openvela.com` ended with `getaddrinfo failed: 1` |
| Process cleanup | `PASS` | host `pgrep` found no QEMU or emulator process after exit |

The DNS client did not respond to Ctrl+C while waiting for its configured
timeouts and retries. This is an open DNS-path defect. It does not invalidate
the proven Ethernet, gateway, or public IPv4 path.

The headless run also showed that `poweroff` or the QEMU exit control path can
return directly to Ubuntu without leaving the earlier WSLg remote-desktop
window behind.

## Clean rebuild and clean runtime validation

A clean rebuild was performed to resolve the historical `-dirty` suffix in the
runtime version string. The first cleanup removed only the target CMake output.
The next configure step correctly refused to mix CMake with residual Make build
state under `nuttx/`:

```text
Please distclean previous make build with `make distclean`
build_exit=2
```

After `make -C nuttx distclean`, the incomplete CMake directory from the failed
configure attempt still existed. A second build attempt correctly failed with:

```text
Error: could not find CMAKE_PROJECT_NAME in Cache
build_exit=2
```

The final cleanup sequence removed both kinds of build state:

```bash
make -C nuttx distclean
./build.sh \
  vendor/openvela/boards/vela/configs/goldfish-arm64-v8a-ap/ \
  --cmake distclean
```

The subsequent build completed all 3,950 reported steps in 2 minutes 9 seconds:

```text
#### build completed successfully (02:09 (mm:ss)) ####
build_exit=0
```

Clean-build artifacts:

| Artifact | SHA256 |
| --- | --- |
| `cmake_out/vela_goldfish-arm64-v8a-ap/nuttx.bin` | `6db92d088cb5210fa9356be2bbeb09646cee58f4e2cbbb550e1e1d74e95c4295` |
| `cmake_out/vela_goldfish-arm64-v8a-ap/vela_ap.bin` | `f534036c31d246ec02de569c5d8717e06b89f7ab8b988bbc806adefc48b6008c` |
| `cmake_out/vela_goldfish-arm64-v8a-ap/.config` | `f46bde188a4b6d75505e581383c2b619630445c55821bc9dda5b692d51451f47` |

The configuration hash is unchanged from the earlier build. The rebuilt binary
contains the clean version string:

```text
dd92bcf4257 Aug 22 2026 17:59:59
```

A recorded headless launch then reached NSH and reported:

```text
NuttX  0.0.0 dd92bcf4257 Aug 22 2026 17:59:59 arm64 ap
```

The runtime string no longer contains `-dirty`. `ifconfig` found loopback
running and the VirtIO `eth0` device present. Automatic IPv4 initialization
remained open because `eth0` was down at `0.0.0.0`. `poweroff` returned to the
Ubuntu shell, and the host process check found no remaining QEMU or emulator
process. The recorder reported command exit code 138 because the emulator
terminates itself with the shutdown signal; the guest shutdown and process
cleanup both completed.

Clean-rebuild evidence files:

| Evidence file | SHA256 | Purpose |
| --- | --- | --- |
| `docs/evidence/raw/2026-08-22_goldfish-clean-rebuild-attempt1-failed.log` | `21ba0f93d84ff693a0e66f7a63a0104aed78adf6d40d7f57000666859a4f9b92` | Residual Make state detection |
| `docs/evidence/raw/2026-08-22_goldfish-clean-rebuild-attempt2-failed.log` | `9e2f0541236ead95a2b133c3175399442ffb17297857d038123a93b999813dee` | Incomplete CMake cache detection |
| `docs/evidence/raw/2026-08-22_goldfish-clean-rebuild.log` | `72373975d9d60a439ceae1bb73ff63107c3dd2ebf70fa7c0d4768cb8c5555003` | Successful 3,950-step clean build |
| `docs/evidence/raw/2026-08-22_goldfish-clean-runtime.log` | `b5b80461da09744c3209e458335825ec7cebbc0c2af4f9d4b924e0523f3e7ab1` | Clean runtime, interface state, and shutdown |

## Remaining follow-up

1. Diagnose why automatic net initialization does not apply the configured
   static address after the late VirtIO network device registration.
2. Diagnose DNS forwarding from guest `10.0.2.3` through QEMU to the WSL DNS
   server `10.255.255.254`, and add a bounded DNS test.
3. Investigate data-partition persistence only if later filesystem tests fail.

## Evidence boundary

The valid claim is a successful Goldfish build and host simulator NSH baseline under WSL2. The result does not validate K1 hardware, K1 boot ownership, K1 peripherals, K1 AI acceleration, or final native-Ubuntu reproducibility.
