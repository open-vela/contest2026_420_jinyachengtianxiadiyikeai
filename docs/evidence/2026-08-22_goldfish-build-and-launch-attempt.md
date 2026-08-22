# Goldfish build and launch attempt

## Conclusion

The official Goldfish ARM64 CMake target built successfully. The emulator process stopped before openvela and NSH started because the host runtime could not load `libpulse.so.0`.

## Scope and stage

* Stage: `PREP`
* Evidence level: `E3`
* Scope: `MEASURED`
* Build verdict: `PASS`
* Emulator verdict: `BLOCKED`

This record covers the command output pasted by the participant on 2026-08-22. It does not prove an openvela boot or NSH command execution.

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

## Additional observations

* The build command printed an early `grep` warning for a malformed path fragment, then selected the expected Goldfish configuration and completed successfully.
* Ubuntu did not have the legacy `ifconfig` command. Future host checks can use `ip addr`; installing `net-tools` is optional.
* The YOLO virtual environment was later activated inside Ubuntu and reported Python 3.10.12, OpenCV 5.0.0, and NumPy 2.2.6.

## Closure procedure

1. Install the Ubuntu package that provides `libpulse.so.0`.
2. Confirm the loader resolves the dependency with `ldd` on the packaged QEMU binary.
3. Relaunch the emulator.
4. Capture the boot transcript through the genuine `nsh>` prompt.
5. Run `help`, `uname -a`, `ps`, `free`, `mount`, and the supported network command inside NSH.
6. Record firmware hashes and the complete raw transcript.

## Evidence boundary

Until the closure procedure passes, the valid claim is limited to a successful Goldfish build. Simulator boot and NSH remain unverified in this run.
