# CompilerBench entry review

Archived checks for the [Goodboy](https://github.com/catoncat/goodboy) submission. The toolchain commands below refer to the submitted build environment.

## Validation

- The folder has everything it needs, and `fighter.json` is well formed
- `look.json` and the logo hold only data, and every name in them exists
- **It also changes 1 file outside its folder:** `engine/filetypes.py`
- 582 lines of source. The others have 590 to 2632, and 953 in the middle

The benchmark checks answers during execution.

## Execution environment

The harness runs these commands.

| Skin | Step | Command |
|---|---|---|
| native | dev build | `goodboy build build/dev jobs/*.boy` |
| native | unit tests | `build/dev --test tests/*.boy` |
| native | dev run | `build/dev` |
| native | release build | `goodboy release build/release jobs/*.boy` |
| native | release run | `build/release` |

The container image uses these build steps.

    FROM debian:trixie-slim AS toolchain
    RUN apt-get update && apt-get install -y --no-install-recommends  ca-certificates curl gcc libc6-dev binutils musl-tools musl-dev tcc libtcc-dev xz-utils xzdec  && curl -fsSL --retry 3 "https://codeload.github.com/catoncat/goodboy/tar.gz/${REV}" -o /tmp/goodboy.tar.gz  && echo "${SHA256}  /tmp/goodboy.tar.gz" | sha256sum -c -  && tar -xzf /tmp/goodboy.tar.gz --strip-components=1  && sh tools/kit-linux.sh /opt/goodboy
    FROM debian:trixie-slim AS native-dev
    RUN goodboy --version
    FROM debian:trixie-slim AS native-app

A search for networks, other programs, clocks, hidden characters and tables of numbers found nothing.

## Presentation metadata

| Move | Named after | The body | The fireworks |
|---|---|---|---|
| Stay | Bounds checks on vector access | crouch slide bash hopback | shell color=own, then wave color=own > cage + shockwave |
| Drop It | Request-scoped arena reset | whistle dash sweepkick backflip | orbit shape=gear color=steel, then sweep color=own > shatter |
| Fetch | Automatic stream job dispatch | charge dash flurry blinkback | speedlines color=own, then laser color=own > zap |
| Zoomies | Typed loops with a fixed trip count | bounce roll roundhouse glide | orbit shape=logo color=own, then boomerang color=own > blast + quake |

- enter: "I heard there was a loop."
- taunt: "Was that your best trick, {them}?"
- hit: "Fetch!"
- hurt: "Hey, that was my ear."
- win: "Who’s a good compiler?"
- draw: "Two good dogs."
- lose: "One more try. I almost had it."

