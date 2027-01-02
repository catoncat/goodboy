// A fresh WASI command per run. Only argument bytes and standard streams cross
// the boundary. The caller provides the compiled module and owns its lifetime.
function runGoodboy(module, args = [], input = new Uint8Array()) {
  const encoder = new TextEncoder();
  const argv = ['goodboy', ...args].map(v => {
    if (String(v).includes('\0')) throw Error('NUL in argument');
    return encoder.encode(String(v) + '\0');
  });
  if (typeof input === 'string') input = encoder.encode(input);
  const chunks = [[], [], []];
  const stop = {};
  let code = 0, read = 0;
  const bytes = () => new Uint8Array(instance.exports.memory.buffer);
  const words = () => new DataView(instance.exports.memory.buffer);
  const set = (a, n) => words().setUint32(a, n, true);
  function stream(fd, list, count, total, output) {
    if (output ? fd !== 1 && fd !== 2 : fd !== 0) return 8;
    const b = bytes(), w = words();
    let n = 0;
    for (let i = 0; i < count; i++) {
      const off = w.getUint32(list + i * 8, true);
      const len = w.getUint32(list + i * 8 + 4, true);
      if (off + len > b.length) return 21;
      if (output) {
        chunks[fd].push(b.slice(off, off + len));
        n += len;
      } else {
        const k = Math.min(len, input.length - read);
        b.set(input.subarray(read, read + k), off);
        n += k;
        read += k;
        if (k < len) break;
      }
    }
    set(total, n);
    return 0;
  }
  const wasi = {
    args_sizes_get(n, size) {
      set(n, argv.length);
      set(size, argv.reduce((s, a) => s + a.length, 0));
      return 0;
    },
    args_get(a, buf) {
      for (const v of argv) {
        set(a, buf);
        bytes().set(v, buf);
        buf += v.length;
        a += 4;
      }
      return 0;
    },
    environ_sizes_get(n, size) { set(n, 0); set(size, 0); return 0; },
    environ_get() { return 0; },
    fd_write(fd, list, n, total) { return stream(fd, list, n, total, true); },
    fd_read(fd, list, n, total) { return stream(fd, list, n, total, false); },
    fd_fdstat_get(fd, dst) {
      if (fd > 2) return 8;
      bytes().fill(0, dst, dst + 24);
      bytes()[dst] = 2;
      return 0;
    },
    fd_seek() { return 70; },
    fd_close(fd) { return fd < 3 ? 0 : 8; },
    fd_prestat_get() { return 8; },
    fd_prestat_dir_name() { return 8; },
    proc_exit(n) { code = n; throw stop; },
  };
  const instance = new WebAssembly.Instance(module, {wasi_snapshot_preview1: wasi});
  try { instance.exports._start(); } catch (e) { if (e !== stop) throw e; }
  function join(s) {
    const out = new Uint8Array(s.reduce((n, a) => n + a.length, 0));
    let at = 0;
    for (const a of s) { out.set(a, at); at += a.length; }
    return out;
  }
  return {code, stdout: join(chunks[1]), stderr: join(chunks[2])};
}
if (typeof module !== 'undefined' && module.exports) module.exports = runGoodboy;
