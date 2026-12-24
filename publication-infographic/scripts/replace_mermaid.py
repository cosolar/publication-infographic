"""Replace fenced Mermaid blocks in Markdown with generated figure files.

Usage:
    python replace_mermaid.py <docs_dir> <figures_dir> <archive_dir> [--ext webp] [--prefix fig-] [--dry]

Matching rule: for each ```mermaid block, the figure id is read from the caption that
follows it (图 12-1 / Figure 12-1 / 图 4-2). If a matching image exists in figures_dir,
the block is replaced by ![caption title](../assets/figures/<prefix><id>.<ext>) and the
Mermaid source is archived. Blocks are processed bottom-up so line numbers stay valid.
Existing image references that still point at an old extension are rewritten too.
"""
import os, re, sys, glob, shutil

def args():
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    return a

def opt(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

docs = args()[0]
figdir = args()[1]
arch = args()[2]
ext = opt("--ext", "webp")
prefix = opt("--prefix", "fig-")
dry = "--dry" in sys.argv
cap_re = re.compile(r"(?:图|Figure)\s*([0-9A-N]+-\d+)\s*(.*?)(?:</b>|$)", re.I)

def img_path(fig):
    for name in (f"{prefix}{fig}.{ext}", f"{fig}.{ext}"):
        p = os.path.join(figdir, name)
        if os.path.exists(p):
            return p
    return None

def caption_at(lines, start):
    for i in range(start, min(start + 8, len(lines))):
        m = cap_re.search(lines[i])
        if m:
            title = re.sub(r"\*+|<[^>]+>", "", m.group(2)).strip(" :：|")
            return m.group(1), title
    return None, ""

os.makedirs(arch, exist_ok=True)
done = []
for p in sorted(glob.glob(os.path.join(docs, "**", "*.md"), recursive=True)):
    lines = open(p, encoding="utf-8").read().split("\n")
    changed = False
    # rewrite stale extensions left by earlier runs
    joined = "\n".join(lines)
    new = re.sub(r"(assets/figures/[\w\-]+)\.(?:png|jpg|jpeg)", r"\1." + ext, joined)
    if new != joined:
        lines = new.split("\n")
        changed = True
    for bi in reversed([i for i, l in enumerate(lines) if l.strip() == "```mermaid"]):
        end = next((j for j in range(bi + 1, len(lines)) if lines[j].strip() == "```"), None)
        if end is None:
            continue
        fig, title = caption_at(lines, end + 1)
        src = img_path(fig) if fig else None
        if not src:
            continue
        stem = os.path.splitext(os.path.basename(p))[0]
        mmd = os.path.join(arch, f"{stem}-{fig}.mmd")
        if not os.path.exists(mmd) and not dry:
            open(mmd, "w", encoding="utf-8").write("\n".join(lines[bi + 1:end]) + "\n")
        alt = (title or f"图 {fig}").replace("[", "(").replace("]", ")")
        rel = f"../assets/figures/{prefix}{fig}.{ext}"
        if not dry:
            lines[bi:end + 1] = [f"![{alt}]({rel})"]
            dst_dir = os.path.join(docs, "assets", "figures")
            os.makedirs(dst_dir, exist_ok=True)
            shutil.copyfile(src, os.path.join(dst_dir, f"{prefix}{fig}.{ext}"))
        done.append((fig, os.path.relpath(p, docs)))
        changed = True
    if changed and not dry:
        open(p, "w", encoding="utf-8").write("\n".join(lines))

print(("would replace" if dry else "replaced") + f": {len(done)}")
for fig, f in sorted(done):
    print(" ", fig, f)
