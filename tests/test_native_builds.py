"""Check native build selection and layout constants without private game inputs."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('native_build', ROOT / 'scripts/build_native_mac.py')
assert spec is not None and spec.loader is not None
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


class NativeBuildTests(unittest.TestCase):
    def test_2711_build_is_registered(self):
        self.assertIn('D1D81C1A-44AD-3342-B6D4-B8DDF2EA6B61', build.BUILDS)
        row = build.BUILDS['D1D81C1A-44AD-3342-B6D4-B8DDF2EA6B61']
        self.assertEqual(row[:2], (2511875, '27.1.1+2511875'))
        self.assertNotIn(2511875, build.ARM64_BUILDS)

    @unittest.skipUnless(shutil.which('clang++'), 'needs clang++')
    def test_supported_headers_match_build_metadata(self):
        for uuid, (number, _, word) in build.BUILDS.items():
            with self.subTest(build=number):
                shifted = number in (2505117, 2511875)
                checks = [f'static_assert(kFm27EngineVersion == {word});',
                          f'static_assert(p_cell_ip == {0x1270 if shifted else 0xcd8});',
                          f'static_assert(p_on_pitch == {0x23b6 if shifted else 0x1e26});',
                          f'static_assert(mg_captain_slot == {0x3529 if shifted else 0x3521});',
                          f'static_assert(mg_routines == {0x8f0 if number == 2505117 else 0x8e8});',
                          f'static_assert(mg_captain_key == {0x8e8 if number == 2505117 else 0x8e0});',
                          f'static_assert(routine_vector_shift == {8 if number == 2511875 else 0});']
                raw_uuid = bytes.fromhex(uuid.replace('-', ''))
                checks += [f'static_assert(selected_uuid[{i}] == {value});' for i, value in enumerate(raw_uuid)]
                source = '#include "fm27_mac_x86_64.h"\nusing namespace fm27mac;\n'
                results = (ROOT / 'port/mac_host/fm27_mac_results.h').read_text()
                result_enum = results.split('enum : uintptr_t {', 1)[1].split('};', 1)[0]
                source += 'enum : uintptr_t {' + result_enum + '};\n'
                goals, yellow, red = (0x8f, 0xaa, 0xab) if shifted else (0x8b, 0xa6, 0xa7)
                checks += [f'static_assert(totals_goals == {goals});',
                           f'static_assert(totals_yellow == {yellow});',
                           f'static_assert(totals_red == {red});']
                source += 'constexpr unsigned char selected_uuid[] = {FM27_MAC_UUID};\n' + '\n'.join(checks)
                result = self.compile(source, number)
                self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which('clang++'), 'needs clang++')
    def test_unmapped_build_is_rejected(self):
        result = self.compile('#include "fm27_mac_x86_64.h"', 9999999)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unknown FM27_MAC_BUILD', result.stderr)

    def compile(self, source, number):
        return subprocess.run(['clang++', '-arch', 'x86_64', '-std=c++17', '-fsyntax-only', '-x', 'c++',
                               '-I', str(ROOT / 'port/mac_host'), f'-DFM27_MAC_BUILD={number}', '-'],
                              input=source, capture_output=True, text=True)


if __name__ == '__main__':
    unittest.main()
