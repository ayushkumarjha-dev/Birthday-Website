import pathlib

for name in ['qa_acceptance.py', 'qa_test.py', 'qa_index.py']:
    p = pathlib.Path('scripts') / name
    if p.exists():
        text = p.read_text(encoding='utf-8', errors='ignore')
        matches = [line.strip() for line in text.splitlines() if 'music' in line.lower() or 'audio' in line.lower()]
        print(f"=== {name} ({len(matches)} matches) ===")
        for m in matches[:10]:
            print("  ", m[:100])
