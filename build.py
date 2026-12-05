"""Compile the patch using locally supplied Papyrus tools and dependencies."""
from pathlib import Path
import argparse
import subprocess
from tools.plugin import interface, patch_plugin

ROOT = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True, help='PapyrusCompiler.exe')
    parser.add_argument('--flags', type=Path, required=True, help='TESV_Papyrus_Flags.flg')
    parser.add_argument('--headers', type=Path, default=ROOT/'build/headers')
    parser.add_argument('--baseline', type=Path, default=ROOT/'baseline')
    args = parser.parse_args()
    compiler, flags, headers, baseline = [p.resolve() for p in (args.compiler, args.flags, args.headers, args.baseline)]
    if not compiler.is_file() or not flags.is_file() or not headers.is_dir():
        parser.error('Supply an existing compiler, flags file and dependency headers directory.')
    if not (baseline/'Source/Scripts/CondiExp_util.psc').is_file():
        parser.error('The baseline must include the unmodified CEE 2.3.0 Source/Scripts directory.')
    for path in (baseline/'Source/Scripts').glob('*.psc'):
        (headers/path.name).write_text(interface(path.read_text(encoding='utf-8-sig')))
    assert 'canwriteface' not in (headers/'CondiExp_util.psc').read_text().lower()
    package = ROOT/'package'
    (ROOT/'build').mkdir(exist_ok=True)
    (package/'Scripts').mkdir(exist_ok=True)
    for path in (package/'Source/Scripts').glob('*.psc'):
        result = subprocess.run([str(compiler), str(path), f'-i={path.parent};{headers}',
                                 f'-o={package}/Scripts', f'-f={flags}'],
                                capture_output=True, text=True, cwd=ROOT/'build', timeout=90)
        (ROOT/'build'/f'{path.stem}.log').write_text(result.stdout+result.stderr)
        print(result.stdout, result.stderr)
        if result.returncode or '0 failed' not in result.stdout:
            raise RuntimeError(f'Compilation failed: {path.name}')
    (package/'Conditional Expressions.esp').write_bytes(
        patch_plugin((baseline/'Conditional Expressions.esp').read_bytes()))

if __name__ == '__main__':
    main()
