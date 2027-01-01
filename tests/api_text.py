"""Check the Goodboy text API in development and release builds."""
import argparse
from pathlib import Path
import subprocess
import tempfile

CLIENT = r'''
fn main() {
    if argc() > 0u {
        let mode = arg(0u);
        if mode == "zero" { let j = json_reader("x\0y"); }
        if mode == "empty" { let j = new JsonReader[1u]; print(show(json_uint(j[0u]))); }
        if mode == "regex" { let a = new Regex[1u]; print(show(match_end(a[0u], "a", 0u))); }
        if mode == "nullable" { let re = pattern("a*"); }
        if mode == "start" { print(show(match_end(pattern("."), "a", 2u))); }
        if mode == "range" { print(show(find_byte("z", 256u, 0u))); }
        if mode == "offset" { print(show(find_byte("z", 0u, 2u))); }
        if mode == "short" { json_expect(json_reader("nul"), "null"); }
        if mode == "token" { json_expect(json_reader("a"), "a\0"); }
        if mode == "overflow" { print(show(json_uint(json_reader("4294967296")))); }
        if mode == "escape" { print(show(json_string_len(json_reader("\"\\ud800\"")))); }
        if mode == "punct" { print(show(u32(json_take(json_reader(""), 0u)))); }
        return;
    }
    let tokens = fields(" \tred\n\rblue\0green " + chr(11u) + "1" + chr(12u));
    if len(fields("  ")) != 0u || len(tokens) != 3u || tokens[1u] != "blue\0green" ||
       parse(tokens[2u]) != 1 { panic("whitespace split"); }
    let bytes = slice("!ab\0cdx", 1u, 6u);
    if find_byte(bytes, 0u, 0u) != 2u || find_byte(bytes, 0u, 3u) != 5u ||
       find_byte(bytes, 120u, 0u) != 5u { panic("bounded byte search"); }
    let p = pattern(slice("X(b.c|cd)Y", 1u, 9u));
    if match_end(p, bytes, 0u) != 4u || match_end(p, bytes, 2u) != 5u ||
       match_end(p, bytes, 5u) != 0u { panic("bounded pattern search"); }
    let b = buffer(1u);
    json_quote(b, bytes + "\"\\");
    if contents(b) != "\"ab\\u0000cd\\\"\\\\\"" { panic("JSON escaping"); }
    let j = json_reader(" [true, 4294967295," + contents(b) + ", \"\\ud834\\udd1e\"]");
    let alias = j;
    json_expect(j, slice("x[!", 1u, 2u));
    if !json_bool(alias) || !json_take(j, 44u) || json_uint(j) != 4294967295u {
        panic("JSON cursor");
    }
    json_expect(j, ",");
    if json_string_len(j) != 7u { panic("quoted bytes"); }
    json_expect(j, ",");
    if json_string_len(j) != 4u { panic("surrogate pair"); }
    json_expect(j, "]");
    print("ok");
}
'''

ERRORS = {
    'zero': 'embedded zero', 'empty': 'empty JSON reader', 'regex': 'empty regex',
    'nullable': 'without empty matches', 'start': 'match start', 'range': 'byte out of range',
    'offset': 'search start', 'short': 'unexpected JSON', 'token': 'unexpected JSON',
    'overflow': 'integer overflow', 'escape': 'missing low surrogate', 'punct': 'punctuation',
}


def exercise(cc, tmp):
    src, app = tmp/'client.boy', tmp/'client'
    src.write_text(CLIENT)
    for mode in ('build', 'release'):
        subprocess.run([cc, mode, app, src], check=True, timeout=60)
        if subprocess.check_output([app], text=True, timeout=10) != 'ok\n':
            raise AssertionError('client did not finish')
        for key, error in ERRORS.items():
            result = subprocess.run([app, key], text=True, capture_output=True, timeout=10)
            if result.returncode != 2 or error not in result.stderr:
                raise AssertionError((key, result))
        print(f'{mode}: text client and {len(ERRORS)} runtime traps passed')
    for expr in ('json_uint(pattern("x"))', 'match_end("x", "x", 0u)', 'fields(0u)'):
        src.write_text('fn main() { let x = ' + expr + '; }\n')
        result = subprocess.run([cc, 'check', src], text=True, capture_output=True, timeout=10)
        if result.returncode == 0 or 'expected' not in result.stderr:
            raise AssertionError((expr, result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('compiler', type=Path, nargs='?',
                        default=Path(__file__).resolve().parents[1]/'build/goodboy')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        exercise(args.compiler.resolve(), Path(tmp))
