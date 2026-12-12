#!/bin/bash
# 비밀글 만들기
#  _secret/ 에 쓴 글을 암호화해서 _posts/personal/비밀글/ 에 넣어줍니다.
#  평문은 절대 깃허브에 올라가지 않습니다.

cd "$(dirname "$0")" || exit 1
REPO="$(pwd)"

pause_exit() {
  echo
  echo "────────────────────────────────────────"
  echo "엔터를 누르면 창이 닫힙니다."
  read -r _
  exit "${1:-0}"
}

echo "════════════════════════════════════════"
echo "  🔒 비밀글 만들기"
echo "════════════════════════════════════════"
echo

# ── 저장소인지 확인 ────────────────────────────
if [ ! -d ".git" ]; then
  echo "❌ 여기는 깃 저장소가 아닙니다."
  echo "   이 파일을 블로그 폴더 안에 두고 실행해주세요."
  pause_exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "❌ python3 가 없습니다."
  echo "   터미널에서 xcode-select --install 을 실행하면 설치됩니다."
  pause_exit 1
fi

if [ ! -f ".tools/secret.py" ]; then
  echo "❌ .tools/secret.py 가 없습니다. 설치가 덜 된 것 같아요."
  pause_exit 1
fi

# ── _secret 폴더 준비 + 깃 제외 확인 ───────────
mkdir -p _secret

if ! grep -qx "_secret/" .gitignore 2>/dev/null; then
  echo "_secret/" >> .gitignore
  echo "✓ .gitignore 에 _secret/ 를 추가했습니다."
  echo "  (원본 글이 깃허브에 올라가지 않게 막는 설정이에요)"
  echo
fi

# 혹시 예전에 올라간 적이 있는지
if git ls-files --error-unmatch _secret >/dev/null 2>&1; then
  echo "⚠️  _secret 폴더가 이미 깃에 등록돼 있습니다."
  echo "    아래 명령으로 빼주세요 (파일은 안 지워집니다):"
  echo
  echo "      git rm -r --cached _secret"
  echo
fi

# ── 글 고르기 ──────────────────────────────────
shopt -s nullglob
FILES=(_secret/*.md)
shopt -u nullglob

if [ ${#FILES[@]} -eq 0 ]; then
  echo "_secret 폴더에 글이 없습니다."
  echo
  echo "먼저 _secret 폴더에 글을 하나 만들어주세요. 예를 들면"
  echo
  echo "  _secret/$(date '+%Y-%m-%d')-제목.md"
  echo
  echo "내용은 평소 글이랑 똑같이 쓰시면 됩니다."
  pause_exit 0
fi

echo "── _secret 폴더의 글 ──"
for i in "${!FILES[@]}"; do
  printf "  %d) %s\n" "$((i+1))" "$(basename "${FILES[$i]}")"
done
echo

if [ ${#FILES[@]} -eq 1 ]; then
  SRC="${FILES[0]}"
  echo "글: $(basename "$SRC")"
else
  printf "몇 번 글을 비밀글로 만들까요? (1-%d) " "${#FILES[@]}"
  read -r n
  case "$n" in
    ''|*[!0-9]*) echo "❌ 숫자를 입력해주세요."; pause_exit 1 ;;
  esac
  if [ "$n" -lt 1 ] || [ "$n" -gt ${#FILES[@]} ]; then
    echo "❌ 1에서 ${#FILES[@]} 사이로 골라주세요."
    pause_exit 1
  fi
  SRC="${FILES[$((n-1))]}"
fi
echo

# ── 비밀번호 ───────────────────────────────────
printf "비밀번호 (화면에 안 보여요): "
read -rs PW1
echo
printf "한 번 더: "
read -rs PW2
echo
echo

if [ "$PW1" != "$PW2" ]; then
  echo "❌ 두 번 입력한 비밀번호가 다릅니다."
  pause_exit 1
fi
if [ ${#PW1} -lt 4 ]; then
  echo "❌ 비밀번호가 너무 짧습니다. 4글자 이상으로 해주세요."
  pause_exit 1
fi

# ── 암호화 ─────────────────────────────────────
echo "── 암호화 ──"
BLOG_SECRET_PW="$PW1" python3 -I .tools/secret.py "$REPO" "$SRC" "$PW1"
RC=$?
unset PW1 PW2
if [ $RC -ne 0 ]; then
  pause_exit 1
fi

echo
echo "════════════════════════════════════════"
echo "  ✅ 비밀글이 만들어졌습니다"
echo "════════════════════════════════════════"
echo
echo "원본은 _secret 폴더에만 있고, 깃허브에는 암호문만 올라갑니다."
echo "비밀번호를 잊어버리면 되살릴 방법이 없으니 꼭 기억해두세요."
echo
echo "이제 글올리기.command 를 실행하면 블로그에 올라갑니다."
pause_exit 0
