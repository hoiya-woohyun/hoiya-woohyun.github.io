#!/usr/bin/env python3
"""private/src/이력서-<판>.html(스타트업·프론트엔드) → 원티드·사람인·리멤버 칸별 붙여넣기 평문.

채용 사이트 칸은 서식을 렌더링하지 않는다. 굵게·링크를 걷어내고 플랫폼별 칸 이름으로 잘라 둔다.
1년 미만 재직 회사는 「퇴사 사유」 줄을 회사 설명 첫 줄에 넣는다(편집원칙 §5.3) —
플랫폼에 사유 전용 칸이 있으면 그 칸에, 없으면 설명 첫 줄 그대로 붙여넣는다.

사용: python3 startup_paste.py <private/src/이력서-스타트업.html> <출력 txt>
"""
import io, re, sys
from paste import items_of, ul_lines, txt

REASON_TEXT = {'계약 종료': '계약 종료(정규직 3개월 뒤)', '계약직': '계약 기간 만료', '회사 폐업': '회사 폐업', '팀 해산': '소속 팀 해산', '폐업': '창업한 회사 폐업'}


def first(pat, s):
    m = re.search(pat, s, re.S)
    return txt(m.group(1)) if m else ''


def section(s, name):
    m = re.search(r'<h2>%s</h2>(.*?)</section>' % name, s, re.S)
    return m.group(1) if m else ''


def bullets(block, top='- ', sub='  › '):
    return [(sub if d else top) + t for d, t in items_of(block)]


def split_co(sec):
    """섹션을 div.co 단위로 — 다음 co 시작 또는 섹션 끝까지."""
    starts = [m.start() for m in re.finditer(r'<div class="co[ "]', sec)]
    return [sec[a:b] for a, b in zip(starts, starts[1:] + [len(sec)])]


def main_companies(sec):
    """현 회사·클레온처럼 본문이 있는 회사 → dict 목록. 이전 경력 묶음은 prev 로 따로."""
    out, prev = [], []
    for c in split_co(sec):
        name = first(r'<h3>(.*?)</h3>', c)
        if name == '이전 경력':
            note = first(r'<p class="co-desc">(.*?)</p>', c)
            for li in re.findall(r'<li>\s*(<div class="prev-head">.*?)</li>', c, re.S):
                prev.append(dict(
                    name=first(r'<b>(.*?)</b>', li), role=first(r'<span class="role">(.*?)</span>', li),
                    term=first(r'<span class="term">(.*?)</span>', li),
                    reason=first(r'<span class="reason">(.*?)</span>', li),
                    desc=first(r'<p>(.*?)</p>', li)))
            out.append(dict(prev_note=note))
            continue
        projs = []
        for p in re.split(r'<div class="proj">', c)[1:]:
            projs.append(dict(
                title=first(r'<h4>(.*?)</h4>', p), note=first(r'<span class="note">(.*?)</span>', p),
                term=first(r'<span class="term">(.*?)</span>', p), lines=bullets(ul_lines(p))))
        head = c.split('<div class="proj">')[0]
        out.append(dict(name=name, role=first(r'<span class="role">(.*?)</span>', c),
                        term=first(r'<span class="term">(.*?)</span>', c),
                        desc=first(r'<p class="co-desc">(.*?)</p>', c), projs=projs,
                        lines=bullets(ul_lines(head)) if not projs else []))
    return [o for o in out if 'name' in o], prev, next((o['prev_note'] for o in out if 'prev_note' in o), '')


def company_body(c):
    """회사 설명 칸 본문 — 프로젝트 소제목 + 불릿."""
    o = [c['desc']] if c['desc'] else []
    for p in c['projs']:
        meta = ' · '.join(x for x in (p['note'], p['term']) if x)
        o += ['', '[%s]%s' % (p['title'], ' (%s)' % meta if meta else '')] + p['lines']
    if c['lines']:
        o += [''] + c['lines']
    return o


def prev_body(p):
    o = []
    if p['reason']:
        o.append('퇴사 사유: %s' % REASON_TEXT.get(p['reason'], p['reason']))
    o.append(p['desc'])
    return o


def build(src):
    s = io.open(src, encoding='utf-8').read()
    W = 60
    o = []
    def head(t, ch='='):
        o.extend(['', ch * W, t, ch * W, ''])
    def field(t):
        o.extend(['', '── %s ' % t + '─' * max(0, W - len(t) - 4)])

    tag = first(r'<p class="tagline">(.*?)</p>', s)
    summary = [t for _, t in items_of(section(s, '요약'))]
    cos, prev, prev_note = main_companies(section(s, '경력'))
    pj = section(s, '개인 프로젝트')
    pj_name, pj_term = first(r'<h3>(.*?)</h3>', pj), first(r'<span class="term">(.*?)</span>', pj)
    pj_body = [first(r'<p class="co-desc">(.*?)</p>', pj)] + bullets(ul_lines(pj)) + \
              ['스택: ' + first(r'<p class="stack"[^>]*>(.*?)</p>', pj)]
    skills = [x.strip() for x in first(r'<p class="stack">(.*?)</p>', section(s, '기술')).split('·')]

    edition = first(r'<title>.*?\((.*?)\)</title>', s) or '스타트업'
    o += ['=' * W, '채용 플랫폼 칸별 붙여넣기 — 배우현 (%s 지원용)' % edition,
          '자동 생성 · 원본 %s' % src, '=' * W, '',
          '· 「── 칸 이름 ──」 아래 내용을 같은 이름 칸에 붙여넣으세요. 구분선은 붙여넣지 마세요.',
          '· 칸 글자 수 제한은 플랫폼마다 바뀝니다. 넘치면 하위 항목(›)부터 줄이세요.',
          '· 1년 미만 재직 회사는 「퇴사 사유」 줄을 함께 넣습니다. 사유 전용 칸이 있으면 그 칸으로 옮기세요.',
          '· 이 파일은 make startup 이 다시 만듭니다. 고칠 곳은 위 원본입니다.']

    intro = [tag, ''] + ['- ' + t for t in summary]

    # ── 원티드
    head('원티드')
    field('이력서 제목'); o.append('배우현 — ' + tag)
    field('간단 소개글'); o += intro
    for c in cos:
        field('경력 · %s' % c['name'])
        o += ['회사명: ' + c['name'], '부서/직책: ' + c['role'], '재직 기간: ' + c['term'], '주요 성과:']
        o += company_body(c)
    for p in prev:
        field('경력 · %s' % p['name'])
        o += ['회사명: ' + p['name'], '부서/직책: ' + p['role'], '재직 기간: ' + p['term'], '주요 성과:']
        o += prev_body(p)
    field('수상 및 기타 · 개인 프로젝트'); o += ['%s (%s)' % (pj_name, pj_term)] + pj_body
    field('스킬'); o.append(', '.join(skills))
    field('링크'); o.append('https://hoiya-woohyun.github.io')

    # ── 사람인
    head('사람인')
    field('이력서 제목'); o.append('처음부터 출시까지 — 프론트엔드 개발자 배우현 (경력 %s)' % first(r'<b>총 경력</b>(.*?) ·', s))
    field('핵심역량 / 자기소개 요약'); o += intro
    for c in cos + prev:
        field('경력 · %s' % c['name'])
        o += ['회사명: ' + c['name'], '직급/직책: ' + c['role'], '근무 기간: ' + c['term'], '담당업무:']
        o += company_body(c) if 'projs' in c else prev_body(c)
    field('포트폴리오 · 개인 프로젝트'); o += ['%s (%s)' % (pj_name, pj_term)] + pj_body
    field('스킬'); o.append(', '.join(skills))

    # ── 리멤버
    head('리멤버')
    field('한 줄 소개'); o.append(tag)
    field('자기소개'); o += ['- ' + t for t in summary]
    for c in cos + prev:
        field('경력 · %s' % c['name'])
        o += ['회사: ' + c['name'], '직책: ' + c['role'], '기간: ' + c['term'], '설명:']
        o += company_body(c) if 'projs' in c else prev_body(c)
    field('프로젝트 · %s' % pj_name); o += ['기간: ' + pj_term] + pj_body
    field('스킬'); o.append(', '.join(skills))

    o += ['', '=' * W, '참고 — 이전 경력 안내 문장 (자기소개 끝에 붙일 때)', '=' * W, '', prev_note]
    return '\n'.join(o).rstrip() + '\n'


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    import pathlib
    pathlib.Path(dst).parent.mkdir(parents=True, exist_ok=True)
    io.open(dst, 'w', encoding='utf-8').write(build(src))
