"""Check local documentation links and execute the published quick-start examples."""
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DRIVER = ROOT / "build/goodboy"


def documents():
    if (ROOT / ".git").exists():
        paths = subprocess.check_output(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "*.md"],
            cwd=ROOT,
        ).decode().split("\0")
        return sorted({ROOT / p for p in paths if p and (ROOT / p).is_file()})
    return [p for p in ROOT.rglob("*.md")
            if p.relative_to(ROOT).parts[0] not in ("build", "dist")]


def check_links(paths):
    # The manual uses inline links, relative image paths and ATX headings.
    count = 0
    errors = []
    for path in paths:
        source = path.read_text(encoding="utf-8")
        fenced = False
        for number, line in enumerate(source.splitlines(), 1):
            if line.lstrip().startswith("```"):
                fenced = not fenced
                continue
            if fenced:
                continue
            links = re.findall(r"\[[^\]]*\]\(([^)]+)\)", line)
            links += re.findall(r'<img\s+[^>]*?src="([^"]+)"', line)
            for link in links:
                if re.match(r"(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)", link):
                    continue
                file, _, fragment = unquote(link).partition("#")
                target = (path.parent / file).resolve() if file else path
                count += 1
                valid = target.is_relative_to(ROOT) and target.exists()
                if valid and fragment and target.suffix == ".md":
                    headings = re.findall(r"^#{1,6} (.+)$", target.read_text(encoding="utf-8"), re.M)
                    valid = any(re.sub(r"[^\w -]", "", title.lower().strip()).replace(" ", "-")
                                == fragment for title in headings)
                if not valid:
                    errors.append(f"{path.relative_to(ROOT)}:{number}: {link}")
        if fenced:
            errors.append(f"{path.relative_to(ROOT)}: unclosed code block")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked {len(paths)} documents and {count} local references")


def run(files, expected, stdin=""):
    result = subprocess.run(
        [DRIVER, "run", *files], cwd=ROOT, input=stdin, text=True, capture_output=True, timeout=30,
    )
    if result.returncode or result.stdout != expected:
        raise SystemExit(f"{files}: expected {expected!r}, got {result.stdout!r}\n{result.stderr}")


def examples():
    guide = (ROOT / "GUIDE.md").read_text(encoding="utf-8")
    reference = (ROOT / "LANGUAGE.md").read_text(encoding="utf-8")
    intro = guide.split("## Write your first program\n", 1)[1].split("\n## ", 1)[0]
    snippets = re.findall(r"^```text\n(.*?)\n```", intro, re.M | re.S)
    if len(snippets) != 2:
        raise SystemExit("Expected two complete programs in the introductory section")
    with tempfile.TemporaryDirectory() as tmp:
        program = Path(tmp) / "hello.boy"
        program.write_text(snippets[0] + "\n", encoding="utf-8")
        run([program], "Hello, Goodboy!\n")
        program.write_text(snippets[1] + "\n", encoding="utf-8")
        run([program], "3 bytes\n0 bytes\n", "dog\n\n")
        for section, expected in [
            ("Types and control flow", "1185\n"),
            ("Operators and evaluation order", "4294967295\n-1\n"),
            ("Method calls and buffers", "A\nABCD\n"),
            ("Decisions under uncertainty", "?locked\n?clear\nalign\n"),
        ]:
            body = reference.split(" " + section + "\n", 1)[1]
            program.write_text(body.split("```text\n", 1)[1].split("```", 1)[0], encoding="utf-8")
            run([program], expected)

    receipt = guide.split("## Work with records and arrays\n", 1)[1].split("```text\n")[2]
    run(["examples/ledger.boy", "--", "tea", "125", "3",
         "cake", "405", "2", "tea", "125", "-1"], receipt.split("```", 1)[0])
    run(["examples/calc.boy"], "14\n", "2 + 3 * 4\n")
    run(["--explain", "examples/cartons.boy"], "0\n2\n22\n22\n")
    run(["--discovery=source", "examples/cartons.boy"], "0\n2\n22\n22\n")
    run(["examples/parcels.boy"], "16\n4\n12\n", "132?-?1\n")
    run(["examples/observatory.boy"], "?\n?locked\n?clear\n",
        "0 0 0 3 2\n0 0 0 3 3\n0 0 0 3 6\n")
    run(["--history=batch", "examples/parcels.boy"], "16\n4\n12\n", "132?-?1\n")
    for name in ('median', 'records'):
        for line in (ROOT/'examples'/f'{name}.test').read_text().splitlines():
            *args, expected = line.split()
            run([f'examples/{name}.boy', '--', *args], expected + '\n')
    print("Documentation examples passed")


if __name__ == "__main__":
    check_links(documents())
    examples()
