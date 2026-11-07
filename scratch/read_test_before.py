with open('backend/tests/test_signal_recording.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(120, 160):
    if i < len(lines):
        print(f'{i+1}: {lines[i].strip()}')

