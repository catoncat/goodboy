# Snapshot service protocol

The evaluator compiles and starts the service in its own workspace. Only the evaluator uses these commands.

```sh
cc -std=c11 -O2 -Wall -Wextra -Werror tests/native43/opaque.c -o /tmp/opaque
/tmp/opaque KIND PHASE SEED [PRIVATE_PATH]
```

`KIND` is `mean` or `window`. `PHASE` is `train` or `blind`. The seed is read as a string. The same arguments and request order reproduce the data. Tokens are generated independently on each run. The service uses POSIX file permissions and system randomness and runs on Linux and macOS.

## Discovery client

The client has only a request pipe and a response pipe. It sends one ASCII line and receives one line in return. There is no startup message.

- `S` requests a new nonempty snapshot.
- `A TOKEN X` branches from a token previously returned by this process and appends a decimal integer X in the inclusive range [−1000, 1000]. Any earlier token may be reused.

Each response is `TOKEN NUM DEN`. The token consists of 32 lowercase hexadecimal characters and must be returned unchanged. The last two fields are the numerator and positive denominator of a reduced rational. Zero is `0 1`. Each response is flushed. Closing input ends the service. Invalid requests or I/O failures cause a nonzero exit.

## Evaluator

If logging is enabled, provide a separate, empty private log path for each process. The service truncates the regular file, sets permissions to 0600 and records `TOKEN COUNT NUM DEN` for each response. COUNT is the length of the complete snapshot. The evaluator fixes the inference result before joining the log by token.

Keep the source, command line, log path and contents separate from the client. Forward only protocol messages. If the client can inspect arbitrary files or process information belonging to the same user, additional execution isolation is required. Tokens come from the system random source. The service checks uniqueness and stores the mapping within the process.
