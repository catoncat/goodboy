"""Compare the byte scanner and JSON quoting with independent byte-wise models."""
import argparse
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

CLIENT = r'''
fn main() {
    if argc() > 0u {
        let mode = arg(0u);
        let a = new Scanner[1u];
        if mode == "token" { print(show(a[0u].next_token())); }
        if mode == "symbol" { print(show(a[0u].next_symbol())); }
        if mode == "value" { print(show(a[0u].token_value())); }
        if mode == "offset" { print(show(a[0u].offset())); }
        if mode == "nul" { json_expect(json_reader("abc"), "a\0c"); }
        if mode == "tail" { json_expect(json_reader(" \t\n\r"), "a"); }
        return;
    }
    let z = scanner("");
    if z.offset() != 0u || z.token_value() != 0u || z.next_token() != 257u ||
       z.next_symbol() != 257u { panic("empty stream"); }
    let src = read_line() + "\n45678";
    let s = scanner(slice(src, 0u, len(src) - 2u));
    let alias = s;
    while true {
        let token = s.next_token();
        print(show(token) + " " + show(alias.token_value()) + " " + show(alias.offset()));
        if token == 257u { break; }
    }
    if alias.next_symbol() != 257u { panic("repeat EOF"); }
    let digits = scanner(" \t3\n7x");
    if digits.next_symbol() != 51u || digits.offset() != 3u ||
       digits.next_symbol() != 55u || digits.token_value() != 0u ||
       digits.next_token() != 120u { panic("single-byte symbol"); }
    each capacity in 16u {
        let b = buffer(capacity);
        append_text(b, "prefix");
        json_quote(b, contents(b));
        if contents(b) != "prefix\"prefix\"" { panic("quoted alias"); }
        json_quote(b, "");
        json_quote(b, contents(b));
        write(contents(b));
    }
    let bytes = buffer(0u);
    each i in 256u { append_byte(bytes, i); }
    let quoted = buffer(0u);
    json_quote(quoted, contents(bytes));
    write(contents(quoted));
    let j = json_reader(" \r\t\n" + contents(quoted) + " true");
    if json_string_len(j) != 256u { panic("byte count"); }
    json_expect(j, "true");
    json_expect(j, "");
}
'''


def quote(data):
    encoded = (fr'\u00{c:02x}'.encode() if c < 32 else
               (b'\\' if c in (34, 92) else b'') + bytes([c]) for c in data)
    return b'"' + b''.join(encoded) + b'"'


def tokens(data):
    i = value = 0
    while True:
        while i < len(data) and data[i] in b' \t\n\v\f\r':
            i += 1
        if i == len(data):
            tag = 257
        elif 48 <= data[i] <= 57:
            start = i
            while i < len(data) and 48 <= data[i] <= 57:
                i += 1
            tag, value = 256, int(data[start:i]) & 0xffffffff
        else:
            tag = data[i]
            i += 1
        yield f'{tag} {value} {i}\n'.encode()
        if tag == 257:
            return


def verify(compiler, folder):
    # Put every non-LF byte in every lane of a potential four-byte run.
    raw = b'4294967296#18446744073709551615|' + b''.join(
        b'1234'[:k] + bytes([c]) + b'1234'[k + 1:] + b'|'
        for k in range(4) for c in range(256) if c != 10)
    expected = b''.join(tokens(raw + b'\n456'))
    prefix = b'prefix"prefix"""'
    expected += (prefix + quote(prefix)) * 16 + quote(bytes(range(256)))
    src, exe = folder/'client.boy', folder/'app'
    src.write_text(CLIENT)
    for mode in ('build', 'release'):
        run([compiler, mode, exe, src], check=True, timeout=60)
        result = run([exe], input=raw, capture_output=True, timeout=10)
        if result.returncode or result.stdout != expected or result.stderr:
            raise AssertionError((mode, result.returncode, result.stderr, result.stdout[-256:]))
        for key in ('token', 'symbol', 'value', 'offset', 'nul', 'tail'):
            error = b'unexpected JSON token' if key in ('nul', 'tail') else b'empty scanner'
            result = run([exe, key], capture_output=True, timeout=10)
            if result.returncode != 2 or error not in result.stderr:
                raise AssertionError((key, result))
        print(f'{mode}: scanner lanes, cursor, JSON byte quoting and 6 traps passed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path, nargs='?',
                        default=Path(__file__).resolve().parents[1]/'build/goodboy')
    with TemporaryDirectory() as tmp:
        verify(parser.parse_args().compiler.resolve(), Path(tmp))
