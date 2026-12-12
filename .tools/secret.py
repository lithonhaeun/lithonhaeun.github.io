#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
비밀글 만들기

_secret/ 에 평범하게 쓴 마크다운 글을 받아서,
내용을 통째로 암호화한 글을 _posts/personal/비밀글/ 에 만들어 줍니다.

저장소에는 암호문만 올라가기 때문에, 비밀번호를 모르면 아무도 못 읽습니다.
글 안에 넣은 사진도 암호문 안에 같이 넣어서 숨깁니다.
"""

import base64
import os
import re
import subprocess
import sys
import mimetypes

MARKER = "LITHON1\n"          # 비밀번호가 맞았는지 확인하는 표시
ITER = 200000                 # 비밀번호를 늘려 쓰는 횟수 (클수록 느리고 안전)
IMG = re.compile(r'(!\[[^\]]*\]\(\s*)([^)\s]+)(\s*(?:"[^"]*")?\s*\))')


def die(msg):
    print(f"\n❌ {msg}")
    sys.exit(1)


def embed_images(text, base_dir, repo):
    """글 안의 사진을 암호문 안에 집어넣습니다 (파일이 따로 안 올라가게)."""
    embedded, skipped, total = [], [], [0]

    def one(m):
        path = m.group(2)
        if path.startswith(('http://', 'https://', 'data:')):
            return m.group(0)

        if path.startswith('/'):
            real = os.path.join(repo, path.lstrip('/'))
        else:
            real = os.path.join(base_dir, path)
        real = os.path.normpath(real)

        if not os.path.isfile(real):
            skipped.append(path)
            return m.group(0)

        mime = mimetypes.guess_type(real)[0] or 'image/png'
        raw = open(real, 'rb').read()
        total[0] += len(raw)
        b64 = base64.b64encode(raw).decode()
        embedded.append((path, len(raw)))
        return m.group(1) + f"data:{mime};base64,{b64}" + m.group(3)

    out = IMG.sub(one, text)
    return out, embedded, skipped, total[0]


def main():
    if len(sys.argv) < 4:
        die("쓰는 법: secret.py <저장소 경로> <글 파일> <비밀번호>")

    repo, src, password = sys.argv[1], sys.argv[2], sys.argv[3]

    if not os.path.isfile(src):
        die(f"글 파일을 못 찾았어요: {src}")
    if len(password) < 4:
        die("비밀번호가 너무 짧아요. 4글자 이상으로 해주세요.")

    text = open(src, encoding='utf-8').read()

    # ── 글 맨 위 설정(front matter)과 본문 나누기 ──────────────
    if not text.startswith('---'):
        die("글 맨 위에 --- 로 감싼 제목 부분이 없어요.")
    try:
        end = text.index('\n---', 3)
    except ValueError:
        die("글 맨 위 --- 가 닫히지 않았어요.")

    front = text[3:end].strip('\n')
    body = text[end + 4:].lstrip('\n')

    if not body.strip():
        die("본문이 비어 있어요.")

    # secret 줄이 이미 있으면 빼기 (다시 만들 때)
    front_lines = [l for l in front.split('\n') if not l.startswith('secret:')]
    front = '\n'.join(front_lines)

    # 제목 뽑기 (화면에 보여주려고)
    m = re.search(r'^title\s*:\s*(.+)$', front, re.M)
    title = m.group(1).strip().strip('"\'') if m else os.path.basename(src)

    # ── 사진 집어넣기 ──────────────────────────────────────────
    body, embedded, skipped, img_bytes = embed_images(
        body, os.path.dirname(os.path.abspath(src)), repo)

    # ── 암호화 ────────────────────────────────────────────────
    plain = (MARKER + body).encode('utf-8')

    # 비밀번호는 환경변수로 넘깁니다. 명령어에 직접 쓰면
    # 터미널 기록(history)이나 프로세스 목록에 남을 수 있어서요.
    proc = subprocess.run(
        ['openssl', 'enc', '-aes-256-cbc', '-pbkdf2', '-iter', str(ITER),
         '-md', 'sha256', '-salt', '-base64', '-A', '-pass', 'env:BLOG_PW'],
        input=plain, capture_output=True,
        env={**os.environ, 'BLOG_PW': password},
    )
    if proc.returncode != 0:
        die("암호화에 실패했어요.\n" + proc.stderr.decode(errors='replace'))

    cipher = proc.stdout.decode().strip()
    if not cipher.startswith('U2FsdGVk'):
        die("암호화 결과가 이상해요. openssl 버전을 확인해주세요.")

    # ── 결과 글 쓰기 ──────────────────────────────────────────
    out_name = os.path.basename(src)
    out_dir = os.path.join('_posts', 'personal', '비밀글')
    out_path = os.path.join(repo, out_dir, out_name)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)

    # 본문에는 안내 한 줄만 둡니다.
    # 잠금 화면은 _layouts/post.html 이 붙여주기 때문에,
    # 글 목록의 미리보기나 검색 결과에 암호문이 섞이지 않아요.
    result = (
        "---\n"
        f"{front}\n"
        f'secret: "{cipher}"\n'
        "---\n\n"
        "🔒 비밀번호를 입력해야 볼 수 있는 글이에요.\n"
    )
    open(out_path, 'w', encoding='utf-8').write(result)

    # ── 결과 알려주기 ─────────────────────────────────────────
    size_kb = len(cipher) // 1024
    print(f"\n  제목      {title}")
    print(f"  만든 글   {out_dir}/{out_name}")
    print(f"  암호문    {size_kb if size_kb else '1 미만'} KB")
    if embedded:
        print(f"  숨긴 사진 {len(embedded)}장 ({img_bytes // 1024} KB)")
        for p, n in embedded:
            print(f"            - {p}  ({n // 1024} KB)")
    if skipped:
        print(f"\n  ⚠︎ 파일을 못 찾아서 그냥 둔 사진 {len(skipped)}장")
        for p in skipped:
            print(f"            - {p}")
        print("    이 사진들은 암호화되지 않아요. 경로를 확인해주세요.")
    if size_kb > 2000:
        print("\n  ⚠︎ 암호문이 2MB를 넘어요. 사진을 줄이는 게 좋아요.")


if __name__ == '__main__':
    main()
