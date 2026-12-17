#!/usr/bin/env python3
# Removes comments and docstrings from a Python file, writing the result to
# stdout. The module docstring is reduced to its first paragraph (kept because
# topic_model.py feeds __doc__ to argparse); every other docstring and every
# "#" comment is removed. Uses tokenize positions so strings keep their "#".
import ast
import io
import sys
import tokenize

src = open(sys.argv[1], encoding="utf-8").read()

# First paragraph of the module docstring, so __doc__.split('\n\n')[0] is unchanged.
module_doc = ast.get_docstring(ast.parse(src), clean=False)
first_para = module_doc.split("\n\n")[0] if module_doc else ""

lines = src.splitlines(keepends=True)
line_start = [0]
for ln in lines:
    line_start.append(line_start[-1] + len(ln))


def offset(row, col):
    return line_start[row - 1] + col


toks = list(tokenize.generate_tokens(io.StringIO(src).readline))
edits = []  # (start, end, replacement)

# Index of the previous significant token (not NL/COMMENT), to detect the
# start of a statement, and whether a STRING token is a bare docstring.
prev_sig = None
for i, tok in enumerate(toks):
    if tok.type == tokenize.COMMENT:
        edits.append((offset(*tok.start), offset(*tok.end), ""))
        continue
    if tok.type in (tokenize.NL, tokenize.COMMENT):
        continue
    if tok.type == tokenize.STRING:
        at_stmt_start = prev_sig is None or prev_sig.type in (
            tokenize.NEWLINE,
            tokenize.INDENT,
            tokenize.DEDENT,
        )
        # The next significant token must end the statement for this to be a
        # standalone string (a docstring), not part of an expression.
        j = i + 1
        while j < len(toks) and toks[j].type in (tokenize.NL, tokenize.COMMENT):
            j += 1
        ends_stmt = j < len(toks) and toks[j].type == tokenize.NEWLINE
        if at_stmt_start and ends_stmt:
            replacement = repr(first_para) if prev_sig is None else "''"
            edits.append((offset(*tok.start), offset(*tok.end), replacement))
    prev_sig = tok

out = src
for start, end, replacement in sorted(edits, reverse=True):
    out = out[:start] + replacement + out[end:]

# Compile to be sure the result is still valid Python.
compile(out, sys.argv[1], "exec")
sys.stdout.write(out)
