# My Weird School 듣기 제작과 재현

[공개 듣기 페이지](https://kingspledu.github.io/word-listening/myweirdschool0203.html)의 기준은 5권, 34개 학습 세트, 영어 항목 680개다. 678개는 사전에 생성한 Gacrux MP3를 재생한다. #11-4(C25)의 TEST 3 4번과 5번은 원문 그대로 브라우저 TTS로 재생한다.

## 제작 파일과 원본

- [전체 Canvas 실행 HTML · 680개](../assets/pronunciation-canvas/my-weird-school/my-weird-school-canvas.html)
- [C26–C34 이어 만들기 HTML · 180개](../assets/pronunciation-canvas/my-weird-school/my-weird-school-remaining-canvas.html)
- [C25 보충·진단 HTML · 2개](../assets/pronunciation-canvas/my-weird-school/my-weird-school-c25-recovery-canvas.html)
- [기존 학습 페이지 원본 JSON](../assets/pronunciation-canvas/my-weird-school/listening-library.json), [Canvas 제작 대본](../assets/pronunciation-canvas/my-weird-school/my-weird-school-tts-book.json), [파일명·책·챕터·TEST·항목 색인](../assets/pronunciation-canvas/my-weird-school/mp3-index.json)
- [C25 원본 ZIP JSON 색인](../assets/pronunciation-canvas/my-weird-school/MWS_C25_V01_MP3_INDEX.json), [CSV 색인](../assets/pronunciation-canvas/my-weird-school/MWS_C25_V01_MP3_INDEX.csv)
- [배포 커밋·678개 MP3 해시·TTS 항목](../assets/pronunciation-canvas/my-weird-school/release-verification.json), [공개 배포 코드와 음원](https://github.com/kingspledu/word-listening/tree/5413123a442dfc2e6b5f3e7d21de01ad9bc73d45)

## 제작 과정과 C25 예외

1. 기존 듣기 페이지의 책·챕터·TEST와 항목의 영어, 한국어 뜻, 순서를 제작 색인에 고정했다. 한 항목당 Gacrux MP3 하나, 학습 세트당 ZIP 하나에 MP3 20개와 JSON·CSV 색인을 넣는다.
2. 완성된 C01–C24, C26–C34를 차례로 검증해 배포했다. C25는 원래 항목 20개 중 18개를 만들었다. 나머지 두 항목의 Gemini 응답은 HTTP 200이었으나 종료 사유가 `PROHIBITED_CONTENT`였고 오디오 데이터가 없었다. 진단 HTML은 입력 차단 사유와 응답 종료 사유를 각각 표시한다.
3. **C25에만 예외를 승인했다.** ZIP의 누락 항목이 TEST 3 4·5번과 정확히 일치할 때에만 18개를 검증해 등록한다. 등록하지 않는 두 위치에는 MP3 매핑을 비워 기존 TTS가 원문을 읽는다. 텍스트, 한국어 뜻, 버튼 순서는 그대로 유지한다. 다른 유닛에는 기존의 완전한 ZIP 규칙을 적용한다.
4. MP3 파일명, 원문 해시, 성우, JSON·CSV 일치와 ZIP CRC를 확인하고 각 MP3를 디코딩했다. 브라우저에서 C25의 두 재생 경로를 확인했다. 공개 파일 해시·버튼 경로 검사와 사람의 발음 청취 검수는 별개다.

## 새 폴더에서 재현

제작 매뉴얼 홈의 [전체 재현 소스 ZIP](https://kingspledu.github.io/audiobook-reader-skill/reproduction-source.zip)을 새 폴더에 풀고 그 폴더에서 실행한다. Python 3.12 이상과 `beautifulsoup4`, ZIP 음원 검사에 `av`, `numpy`가 필요하다.

```powershell
python -m pip install beautifulsoup4 av numpy
git clone https://github.com/kingspledu/word-listening.git word-listening
git -C word-listening checkout --detach 26c9bc3b9578aa8e75c593d67ba588070d54d8d1
python workbook-production/build_my_weird_school_tts.py
python scripts/verify_mws_pronunciation_release.py --restore-c25-dir input-c25
python workbook-production/stage_my_weird_school_release.py --downloads input-c25 --out output/verified-c25 --allow-c25-mixed
```

복원 명령은 이미 공개된 MP3 18개를 해시로 확인하고 원본 색인과 묶어 C25 입력 ZIP을 다시 만든다. ZIP의 압축 메타데이터는 달라질 수 있다. 이전의 33세트 배포본에서 위 명령을 실행하면 C25 HTML 및 새 음원 18개를 `output/verified-c25`에 스테이징한다. `--allow-c25-mixed`는 해당 예외를 적용할 때만 입력한다.

초기 상태에서 C26–C34와 C25 보충 HTML을 다시 만들려면 새 체크아웃에서 커밋 `51d15e8c9e73df2bc1964ce1228375acd8f6bd74`를 선택하고, 같은 `input-c25`를 사용해 `python workbook-production/build_my_weird_school_missing_tts.py --downloads input-c25`를 실행한다. 실제 생성은 다운로드한 HTML의 전체 코드를 Gemini Canvas에 붙여 넣어 실행한다. C25 진단본은 사건 재현용이며 두 항목이 Gemini에서 합성된다는 보장은 없다.

## 공개 결과 검사

```powershell
python scripts/verify_pronunciation_canvas.py
python scripts/verify_mws_pronunciation_release.py
```

[템플릿 검사기](../scripts/verify_pronunciation_canvas.py)는 HTML과 원문·색인 대응을 검사한다. [공개 결과 검사기](../scripts/verify_mws_pronunciation_release.py)는 현재 페이지의 680개 버튼 데이터와 678개 공개 MP3의 SHA-256을 대조한다. 제작 소스에는 [전체 Canvas 생성기](../workbook-production/build_my_weird_school_tts.py), [누락분 생성기](../workbook-production/build_my_weird_school_missing_tts.py), [배포 준비 검사기](../workbook-production/stage_my_weird_school_release.py), [재생 코드](../workbook-production/my-weird-school-playback.js)가 포함된다.
