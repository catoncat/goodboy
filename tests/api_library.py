"""Check the Goodboy library API in development and release builds."""
import argparse
import base64
import hashlib
from pathlib import Path
import resource
import subprocess
import tempfile

PROGRAM = r'''
fn trip(name: str) {
    if name == "close" {
        let f = temp_file();
        let alias = f;
        file_close(f);
        file_close(alias);
    }
    if name == "mode" {
        let f = temp_file();
        file_write(f, "abc");
        print(file_read_line(f));
    }
    if name == "file" { let f = new File[1u]; file_rewind(f[0u]); }
    if name == "big" { let a = new BigNat[1u]; print(big_decimal(a[0u])); }
    if name == "huff" { let a = new Huffman[1u]; print(huffman_data(a[0u])); }
    if name == "csv" { let a = new CsvReader[1u]; print(show(len(csv_read(a[0u], 1u)))); }
    if name == "date" { print(show(parse_date("2100-02-29"))); }
    if name == "b64" { print(base64_decode("AB==")); }
    if name == "limit" { print(huffman_unpack(huffman_pack("abra"), 2u)); }
    if name == "fields" { print(show(len(csv_read(csv_reader("a,b,c"), 2u)))); }
    if name == "zero" { let r = csv_reader("a\0b"); }
    if name == "quoted" { let fields = csv_read(csv_reader("\"not closed"), 2u); }
}

fn main() {
    if argc() > 0u { trip(arg(0u)); return; }
    let raw = slice("x\0a\r\nxyz", 1u, 6u) + chr(255u);
    print(base64_encode(sha256(raw)));
    if base64_decode(base64_encode(raw)) != raw { panic("base64 bytes"); }
    if base64_decode("") != "" { panic("base64 empty"); }
    let odd = lcg_bytes(73u, 71u, 22695477u, 1u);
    print(base64_encode(odd));
    let block = huffman_pack(odd);
    if huffman_unpack(block, 100u) != odd { panic("huffman bytes"); }
    if int(len(huffman_data(block))) != (huffman_bits(block)+7)/8 { panic("huffman length"); }
    if huffman_unpack(huffman_pack("aaaa"), 4u) != "" { panic("empty code"); }
    let factors = new u32[3u];
    factors[0u] = 4294967295u; factors[1u] = 5823u; factors[2u] = 211333357u;
    let a = big_product(factors);
    let b = big_inc(a);
    print(big_decimal(big_mul(a,b)));
    factors[2u] = 0u;
    print(big_decimal(big_product(factors)));
    print(big_decimal(big_product(new u32[0u])));
    print(iso_date(-1) + " " + show(iso_weekday(-1)));
    print(iso_date(parse_date("2000-02-29")));
    print(show(iso_weekday(-9223372036854775808)));
    let fields = new str[3u];
    fields[0u] = "a,b"; fields[1u] = "x\"y"; fields[2u] = "1\r\n2";
    let out = buffer(2u);
    csv_write(out, fields);
    fields[1u] = "";
    csv_write(out, fields);
    let text = contents(out);
    let reader = csv_reader(text);
    let row = csv_read(reader, 5u);
    let next = csv_read(reader, 5u);
    if len(row) != 3u || row[0u] != "a,b" || row[1u] != "x\"y" || row[2u] != "1\r\n2" {
        panic("csv round trip");
    }
    if next[1u] != "" || len(csv_read(reader, 5u)) != 0u || text[0u] != 34u { panic("csv eof"); }
    let trailing = csv_read(csv_reader(",,"), 4294967295u);
    if len(trailing) != 3u || trailing[2u] != "" { panic("empty final field"); }
    let f = temp_file();
    file_write(f, "\r\nabc\0def\n" + raw);
    file_rewind(f);
    if file_read_line(f) != "" || file_eof(f) { panic("blank line"); }
    if file_read_line(f) != "abc\0def" { panic("binary line"); }
    if file_read_line(f) != "\0a" { panic("crlf"); }
    if file_read_line(f) != "x" + chr(255u) || file_eof(f) { panic("last line"); }
    if file_read_line(f) != "" || !file_eof(f) { panic("eof"); }
    file_close(f);
    each i in 96u {
        let scratch = temp_file();
        let out = buffer(1u);
        let alias = out;
        alias.append_text("check cleanup");
        file_write(scratch, contents(out));
        if i % 2u == 0u { file_close(scratch); }
    }
}
'''

TRAPS = {
    "close": "file is not open", "mode": "rewind before reading", "file": "file is not open",
    "big": "uninitialized BigNat", "huff": "uninitialized Huffman", "csv": "uninitialized CSV",
    "date": "bad ISO day", "b64": "Base64 padding", "limit": "invalid Huffman block",
    "fields": "too many CSV fields", "zero": "embedded zero", "quoted": "unterminated CSV",
}


def reference():
    raw = b'\0a\r\nx\xff'
    x, values = 73, []
    for _ in range(71):
        x = (x*22695477+1) & 0xffffffff
        values.append(x >> 24)
    a = 4294967295 * 5823 * 211333357
    return [base64.b64encode(hashlib.sha256(raw).digest()).decode(),
            base64.b64encode(bytes(values)).decode(), str(a*(a+1)), '0', '1',
            '1969-12-31 3', '2000-02-29', str((-(2**63)+3)%7+1)]


def limited_files():
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    if soft > 32 or soft == resource.RLIM_INFINITY:
        resource.setrlimit(resource.RLIMIT_NOFILE, (32, hard))


def exercise(cc, tmp):
    source, app = tmp/'client.boy', tmp/'client'
    source.write_text(PROGRAM)
    for mode in ('build', 'release'):
        subprocess.run([cc, mode, app, source], check=True, timeout=60)
        output = subprocess.check_output([app], text=True, timeout=10, preexec_fn=limited_files)
        if output.splitlines() != reference():
            raise AssertionError((mode, output, reference()))
        for name, want in TRAPS.items():
            p = subprocess.run([app, name], text=True, capture_output=True, timeout=10)
            if p.returncode != 2 or want not in p.stderr:
                raise AssertionError((mode, name, p))
        print(f'{mode}: binary, dates, CSV, big numbers, 96 temporary files and {len(TRAPS)} traps passed')
    for value in ('big_product(new int[1u])', 'sha256(13u)', 'csv_read("abc", 2u)',
                  'huffman_unpack("abc", 4u)', 'file_eof(new File[1u])'):
        source.write_text('fn main() { let x = ' + value + '; }\n')
        p = subprocess.run([cc, 'check', source], text=True, capture_output=True, timeout=10)
        if p.returncode == 0 or 'expected' not in p.stderr:
            raise AssertionError((value, p))
    print('5 type mismatches rejected by frontend')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path, nargs='?',
                        default=Path(__file__).resolve().parents[1]/'build/goodboy')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        exercise(args.compiler.resolve(), Path(tmp))
