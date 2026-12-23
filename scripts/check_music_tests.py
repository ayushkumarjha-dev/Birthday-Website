import pathlib

for p in pathlib.Path('scripts').glob('*.py'):
    text = p.read_text(encoding='utf-8', errors='ignore')
    matches = [line.strip() for line in text.splitlines() if 'musicBtn' in line]
    if matches:
        print(f"{p.name}: {matches}")
