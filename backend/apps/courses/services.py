"""
Tashqi servislar bilan ishlash:
- Judge0 API (kod baholash)
- Diagnostik test hisoblash
"""
import requests
import subprocess
import tempfile
from urllib.parse import urlparse
from django.conf import settings


# ─── Judge0 ──────────────────────────────────────────────────────────────────

JUDGE0_URL     = getattr(settings, 'JUDGE0_URL', 'http://localhost:2358').rstrip('/')
JUDGE0_API_KEY = getattr(settings, 'JUDGE0_API_KEY', '')
JUDGE0_HEADERS = {'Content-Type': 'application/json'}

if JUDGE0_API_KEY:
    if 'rapidapi.com' in JUDGE0_URL:
        JUDGE0_HEADERS['X-RapidAPI-Key'] = JUDGE0_API_KEY
        JUDGE0_HEADERS['X-RapidAPI-Host'] = urlparse(JUDGE0_URL).netloc
    else:
        JUDGE0_HEADERS['Authorization'] = f'Bearer {JUDGE0_API_KEY}'


def judge0_submit(code: str, stdin: str = '', expected_output: str = '') -> dict:
    """
    Judge0 ga bitta test case yuborish.
    Qaytaradi: {'token': '...', 'status': {...}, ...}
    """
    payload = {
        'language_id':      getattr(settings, 'JUDGE0_LANGUAGE_ID', 51),  # C#
        'source_code':      code,
        'stdin':            stdin,
        'expected_output':  expected_output,
        'cpu_time_limit':   getattr(settings, 'JUDGE0_CPU_TIME_LIMIT', 2),
        'memory_limit':     getattr(settings, 'JUDGE0_MEMORY_LIMIT', 262144),
    }
    resp = requests.post(
        f'{JUDGE0_URL}/submissions?base64_encoded=false&wait=false',
        json=payload,
        headers=JUDGE0_HEADERS,
        timeout=getattr(settings, 'JUDGE0_REQUEST_TIMEOUT', 15),
    )
    resp.raise_for_status()
    return resp.json()


def judge0_get_result(token: str) -> dict:
    """Token orqali natijani olish."""
    resp = requests.get(
        f'{JUDGE0_URL}/submissions/{token}?base64_encoded=false',
        headers=JUDGE0_HEADERS,
        timeout=getattr(settings, 'JUDGE0_REQUEST_TIMEOUT', 15),
    )
    resp.raise_for_status()
    return resp.json()


def run_all_test_cases(code: str, test_cases: list) -> list:
    """
    Barcha test case'larni yuborib, natijalarni qaytaradi.
    test_cases: [{'input': '...', 'output': '...'}]
    """
    results = []
    for tc in test_cases:
        try:
            submission = judge0_submit(code, tc.get('input', ''), tc.get('output', ''))
            results.append({
                'token':    submission.get('token'),
                'input':    tc.get('input', ''),
                'expected': tc.get('output', ''),
                'status':   'pending',
            })
        except Exception as e:
            results.append({
                'token':    None,
                'input':    tc.get('input', ''),
                'expected': tc.get('output', ''),
                'status':   'error',
                'message':  str(e),
            })
    return results


def run_csharp_locally(code: str, test_cases: list, time_limit_ms: int = 2000) -> list:
    """
    Local development fallback for C# checks.

    This is not a production sandbox. It is intended only for DEBUG/local use
    when Judge0 is not available.
    """
    timeout = max(1, int((time_limit_ms or 2000) / 1000))

    with tempfile.TemporaryDirectory(prefix='coderswar-cs-') as tmp:
        project_dir = tmp
        csproj_path = f'{project_dir}/LocalRunner.csproj'
        program_path = f'{project_dir}/Program.cs'

        with open(csproj_path, 'w', encoding='utf-8') as fh:
            fh.write(
                '<Project Sdk="Microsoft.NET.Sdk">\n'
                '  <PropertyGroup>\n'
                '    <OutputType>Exe</OutputType>\n'
                '    <TargetFramework>net5.0</TargetFramework>\n'
                '    <ImplicitUsings>false</ImplicitUsings>\n'
                '    <Nullable>disable</Nullable>\n'
                '  </PropertyGroup>\n'
                '</Project>\n'
            )
        with open(program_path, 'w', encoding='utf-8') as fh:
            fh.write(code)

        build = subprocess.run(
            ['dotnet', 'build', project_dir, '--nologo', '-v:q'],
            capture_output=True,
            text=True,
            timeout=max(45, timeout * 10),
        )
        if build.returncode != 0:
            msg = (build.stderr or build.stdout or 'Compilation error').strip()
            return [
                {
                    'input': tc.get('input', ''),
                    'expected': tc.get('output', ''),
                    'actual': '',
                    'status_id': 6,
                    'status_desc': 'Compilation Error',
                    'passed': False,
                    'runtime_ms': None,
                    'memory_kb': None,
                    'error': msg[:2000],
                }
                for tc in test_cases
            ]

        dll_path = f'{project_dir}/bin/Debug/net5.0/LocalRunner.dll'
        results = []
        for tc in test_cases:
            expected = str(tc.get('output', '')).strip()
            try:
                run = subprocess.run(
                    ['dotnet', dll_path],
                    input=str(tc.get('input', '')),
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                )
                actual = (run.stdout or '').strip()
                stderr = (run.stderr or '').strip()
                passed = run.returncode == 0 and actual == expected
                results.append({
                    'input': tc.get('input', ''),
                    'expected': expected,
                    'actual': actual,
                    'status_id': 3 if passed else 6,
                    'status_desc': 'Accepted' if passed else ('Runtime Error' if run.returncode else 'Wrong Answer'),
                    'passed': passed,
                    'runtime_ms': None,
                    'memory_kb': None,
                    'error': stderr[:2000],
                })
            except subprocess.TimeoutExpired:
                results.append({
                    'input': tc.get('input', ''),
                    'expected': expected,
                    'actual': '',
                    'status_id': 5,
                    'status_desc': 'Time Limit Exceeded',
                    'passed': False,
                    'runtime_ms': None,
                    'memory_kb': None,
                })

        return results


# ─── Diagnostik test ─────────────────────────────────────────────────────────

# To'g'ri javoblar (question_id 1-20 -> to'g'ri variant indeksi 0-based)
# Frontend diagnostic.html savollariga mos (QUESTIONS[i].answer, i+1 = question_id)
CORRECT_ANSWERS = {
    '1':  0,   # Microsoft
    '2':  0,   # int x = 5;
    '3':  1,   # 10 % 3 = 1
    '4':  0,   # str1 + str2
    '5':  0,   # do...while kamida bir marta
    '6':  0,   # int[] arr = new int[5];
    '7':  0,   # void — hech narsa qaytarmaydi
    '8':  0,   # Ma'lumotlarni yashirish
    '9':  0,   # Ob'ekt mavjud emasligi
    '10': 0,   # Ha, 2 chiqaradi
    '11': 0,   # Tsikldan chiqish uchun
    '12': 0,   # Interface faqat metod imzolarini
    '13': 0,   # O(n²)
    '14': 0,   # Xatolarni ushlash
    '15': 0,   # Sinf nusxasisiz to'g'ridan-to'g'ri
    '16': 0,   # s.Length = 5
    '17': 0,   # Rekursiyani to'xtatuvchi shart
    '18': 0,   # Ma'lumotlar to'plamini so'rov qilish
    '19': 0,   # O(n log n)
    '20': 0,   # Asinxron operatsiyalarni boshqarish
}


def calculate_diagnostic_level(answers: dict) -> tuple[int, str]:
    """
    Javoblarni baholaydi va darajani aniqlaydi.
    Qaytaradi: (score, level_str)
    score: 0-20, level: 'beginner'|'intermediate'|'advanced'
    """
    score = sum(
        1 for q_id, ans in answers.items()
        if str(CORRECT_ANSWERS.get(str(q_id))) == str(ans)
    )
    score = min(score, 20)

    if score <= 6:
        level = 'beginner'
    elif score <= 13:
        level = 'intermediate'
    else:
        level = 'advanced'

    return score, level
