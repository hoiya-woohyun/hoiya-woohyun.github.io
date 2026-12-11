#!/usr/bin/env python3
"""산출물 회귀 검사 — 수치가 한 문서 안에서 두 번 쓰이지 않았는지,
정직성 표지가 살아 있는지 본다. 통과/실패를 종료 코드로 낸다."""
import re, sys, html as H, pathlib

site = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else '.')

def plain(p):
    s = p.read_text(encoding='utf-8')
    s = re.sub(r'<(style|script)\b.*?</\1>', '', s, flags=re.S)
    return H.unescape(re.sub(r'<[^>]+>', ' ', s))

METRICS = ['115초', '8.1분', '10개 저장소']
# 문서 간 정합 — 같은 사실이 세 문서에서 한 표기로만 쓰여야 한다.
# 한 문서만 고치고 다른 둘을 놓친 회귀가 실제로 있었다(43건 vs 40건+봇 3건).
# 항목: 금지 표기 → (정본 표기, 이유). 정본은 docs/편집원칙.md §3.10.
VARIANTS = {
    '론칭':            ('런칭', '표기 통일 — 실무 표기 우선(2026-11-17 사용자 요청)'),
    '단지 관리자 운영툴': ('관리사무소 운영툴', '제품명 통일 — 사내 운영 콘솔과 구분(2026-11-17 사용자 결정)'),
    '(주)':             ('주식회사 …', '회사명은 전부 주식회사 접두 형식'),
    'HT Beyond':       ('주식회사 에이치티비욘드', '영문 표기 금지'),
    '년차':            ('7년 10개월', '경력은 한 축으로'),
    '나머지 43건':      ('40건 … (나머지 3건은 봇 생성분)', '원장 §⑤: 팀원 40 · 봇 3'),
    'pre_build':       ('PR 사전 빌드 워크플로', '사내 워크플로 이름 노출'),
    '리드타임':         ('버그 처리 시간', '면접관·기획자가 쓰지 않는 통계 용어'),
    '결함 유입':        ('신규 버그 접수', '면접관·기획자가 쓰지 않는 통계 용어'),
    '상위 10% 구간':    ('오래 걸릴 때', '면접관·기획자가 쓰지 않는 통계 용어'),
    '이 문서에 대하여':  ('(섹션 없음)', '경력기술서에 문서 설명 섹션을 두지 않는다'),
}

MARKERS = {
    # 포트폴리오 = 01 개인 제품 + 02 회사 사례 3건(2026-11-08 Work 절 복원). 정직성 표지:
    # 대조 범위 선언 · 회사 산출물과의 경계 · 아직 막지 못한 노출 경로의 인정.
    # 2026-11-17 포트폴리오를 프로젝트 카드 형식으로 개편하며 01 Project 의 사례 글과 머리말을 걷어냄
    # 2026-11-26 하단 대조 범위 문장 삭제(사용자 결정, B-028 번복) — 8년 차 포트폴리오 표본 10건 중
    # 맨 끝에 근거 방법을 적은 곳 0건. 측정 조건은 경력기술서 「지표 근거」 표가 맡는다
    'index.html': [],
    # 이력서의 개인 셀프 리뷰 게이트 항목은 2026-11-16 사용자 결정으로 삭제
    'resume.html': [],
    # 경력기술서 해명 단락은 2026-11-16 삭제 — 남은 정직성 문구는 지표 근거 표 안에 있다:
    # 구조 값이 전후 측정이 아님(§1.8). 사이니지 CMS 버그 처리 시간 지표(인과 미분리 표지)는
    # 근거 부족으로 2026-11-17 사용자 결정에 따라 삭제
    'career.html': ['전후 측정값이 아닌 구조 값'],
}

bad = 0
# private/ 는 사내 지표와 남의 이력서 원문(말투비교/raw · corpus)이 있는 곳이라 git 에 올라가면 안 된다.
# .gitignore 를 실수로 고치거나 `git add -f` 한 경우를 잡는다. git 저장소가 아니면 조용히 건너뛴다.
import subprocess
try:
    tracked = subprocess.run(['git', '-C', str(site), 'ls-files', '--', 'private'],
                             capture_output=True, text=True, check=True).stdout.split()
except (OSError, subprocess.CalledProcessError):
    tracked = []
if tracked:
    print('❌ private/ 가 git 에 추적됨 %d건 %s — git rm --cached 로 빼야 한다' % (len(tracked), tracked[:3])); bad += 1
for name in ('index.html', 'resume.html', 'career.html'):
    t = plain(site / name)
    # 중복 금지는 이력서 resume.html(한 장 안)에만 적용. 나머지 둘은 서술 + 지표 표 반복이 설계다.
    dup = [m for m in METRICS if t.count(m) > 1] if name == 'resume.html' else []
    if dup:
        print('⚠️  %-15s 수치 중복 %s' % (name, dup)); bad += 1
    miss = [m for m in MARKERS.get(name, []) if m not in t]
    if miss:
        print('❌ %-15s 정직성 표지 누락 %s' % (name, miss)); bad += 1
    var = [(v, VARIANTS[v][0]) for v in VARIANTS if v in t]
    if var:
        for v, canon in var:
            print('❌ %-15s 표기 불일치 %r → %r' % (name, v, canon))
        bad += 1
    if not dup and not miss and not var:
        scope = '수치 중복 없음 · ' if name == 'resume.html' else ''
        print('✅ %-15s %s표지 %d건 유지' % (name, scope, len(MARKERS.get(name, []))))
# 2쪽 이력서 두 판(편집원칙 §5) — 사이트에 싣지 않아 private/site/ 에 빌드된다. 요약과 경력 본문에
# 같은 지표를 두 번 쓰지 않는다(§5.2): 화살표 지표·DAU·브랜드 수·팀 규모가 문서 안에서 한 번만 나와야 한다.
for key, label in (('startup', '스타트업본'), ('frontend', '프론트엔드본')):
    page = site / 'private' / 'site' / ('resume-%s.html' % key)
    if not page.exists():
        continue
    t = plain(page)
    keys = set(re.findall(r'[\d.,]+\s*[가-힣%]*\s*→\s*(?:약\s*)?[\d.,]+\s*[가-힣%]*', t))
    keys |= {'DAU 약 5만', '브랜드 7종', '2명 → 5명'}
    dup = sorted(k for k in keys if t.count(k) > 1)
    var = [v for v in VARIANTS if v in t]
    if dup or var:
        if dup: print('⚠️  %-15s 수치 중복 %s' % (label, dup))
        for v in var: print('❌ %-15s 표기 불일치 %r → %r' % (label, v, VARIANTS[v][0]))
        bad += 1
    else:
        print('✅ %-15s 수치 중복 없음 · 표기 통일' % label)
sys.exit(1 if bad else 0)
