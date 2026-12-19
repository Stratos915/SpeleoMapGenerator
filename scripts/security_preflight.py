"""Limited, reproducible static checks for the exact plugin ZIP (not Bandit)."""
import argparse
import ast
import hashlib
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile

DANGEROUS_CALLS = {"eval", "exec", "os.system", "os.popen", "subprocess.Popen",
                   "subprocess.run", "subprocess.call", "pickle.load", "pickle.loads",
                   "yaml.unsafe_load", "yaml.load", "extractall"}
SECRET_PATTERNS = {
    "private key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "AWS access key": re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "GitHub token": re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"),
    "Google API key": re.compile(rb"\bAIza[A-Za-z0-9_-]{35}\b"),
}
SUFFIXES = {".py", ".txt", ".png", ".js", ""}


def dotted(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return dotted(node.value) + "." + node.attr
    return ""


def audit(path):
    hits = []
    total = python = 0
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None:
            raise ValueError("Invalid archive CRC")
        names = set()
        for f in z.infolist():
            p = PurePosixPath(f.filename)
            if (f.filename in names or p.parts[0] != "SpeleoMapGenerator"
                    or ".." in p.parts or "\\" in f.filename
                    or any(x.startswith(".") for x in p.parts)
                    or p.suffix not in SUFFIXES
                    or not stat.S_ISREG(f.external_attr >> 16)
                    or f.external_attr >> 16 & 0o111):
                raise ValueError("Unexpected archive member: " + f.filename)
            names.add(f.filename)
            b = z.read(f)
            total += len(b)
            if p.suffix == ".py":
                python += 1
                for n in ast.walk(ast.parse(b, filename=f.filename)):
                    if isinstance(n, ast.Call):
                        name = dotted(n.func)
                        if name in DANGEROUS_CALLS or name.rsplit(".", 1)[-1] == "extractall":
                            hits.append((f.filename, n.lineno, name))
                        if any(k.arg in ("shell", "verify") and isinstance(k.value, ast.Constant)
                               and (k.arg == "shell" and k.value.value is True
                                    or k.arg == "verify" and k.value.value is False)
                               for k in n.keywords):
                            hits.append((f.filename, n.lineno, "review shell/TLS argument"))
            if p.suffix != ".png":
                for label, pattern in SECRET_PATTERNS.items():
                    if pattern.search(b):
                        hits.append((f.filename, None, label))  # never print matching secret
    print("SHA256:", hashlib.sha256(path.read_bytes()).hexdigest())
    print(f"{len(names)} files; {python} Python modules; {total} uncompressed bytes")
    for hit in hits:
        print("REVIEW:", *hit)
    print("Limited static flags:", len(hits))
    return not hits


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("zip", type=Path)
    raise SystemExit(0 if audit(p.parse_args().zip) else 1)
