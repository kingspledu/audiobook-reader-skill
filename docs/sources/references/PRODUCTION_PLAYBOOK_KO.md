# TTS HTML부터 오디오북 읽기 사이트까지: 재현용 제작 매뉴얼

기준일: 2026-12-06 · 문서 규격: audiobook-production-playbook-3 · 신규 TTS 규약: dramatic-tts-2 · 대상: 제작을 이어받는 AI와 작업자.

이 문서는 실제 사용한 소스, 입력 계약, 실행 순서, 실패 처리와 검증 범위를 연결한다. 편집 판단, Canvas 호스트의 음성 생성 지원, 실제 청취와 실기기 검사는 별도로 확인한다. 발음 제작 규격에는 이미 공개된 워크북 표현을 넣은 기준 HTML 두 개가 포함된다.

## 01. AI가 먼저 읽을 실행 계약

- **워크북과 My Weird School 발음 프로젝트는 [발음 제작 필수 규격](PRONUNCIATION_CANVAS_CONTRACT.md)을 반드시 따른다.** Gacrux 고정, 최대 1,000개를 한 HTML로 순차 실행, 유닛당 개별 MP3 20개와 두 색인을 ZIP으로 저장한다. 공식 실행본은 공개 빌드의 검사를 통과해야 한다.
- 읽기 HTML을 먼저 만든다. 기존 사이트가 있으면 본문·문단 ID·문장 ID·삽화·어휘를 보존한다. 오디오 추가 때문에 읽기 HTML을 새로 생성하지 않는다.
- 원문을 요약·번역·보충하지 않는다. 원문 추출, 화자 판정, 문장 분할, 음성 생성, 정렬, 배포를 독립된 단계로 기록한다.
- 한 문장 또는 그 안에서 화자가 바뀌는 한 발화 = 한 요청 = 한 MP3. 서로 다른 문장을 요청 하나로 합치지 않는다. 기존 다문장 음원은 이관 자료로 표시하고 신규 제작 규칙과 혼동하지 않는다.
- voice와 persona는 전 장 공통 배역표에서 고정한다. 1인칭 서술과 주인공 독백은 같은 인물이다. 대사·나레이션·독백의 발성 차이 때문에 다른 배우로 바꾸지 않는다.
- 문장별 연기 지침은 본문과 분리한다. 미확정 화자를 임시 나레이터로 대체하거나 검토 상태를 자동 승인하지 않는다.
- 신규 제작은 배역의 말투·억양 프로필과 검수용 읽기 대본을 먼저 작성한다. 검토자가 원문·화자·연기·연결을 확인한 입력 지문의 검수 기록이 있어야 TTS HTML을 생성한다.
- API 키를 직접 입력하지 않는 Gemini Canvas 실행만 사용한다. 일반 GitHub Pages에서 생성 버튼이 보인다고 실제 음성 생성이 가능한 것은 아니다.
- ZIP은 개별 MP3 묶음이다. 서버에서 장 전체를 합치거나 문단 경계 무음을 잘라 업로드하지 않는다. 화자별 상수 gain만 보정한다. 동일 문단의 연결은 브라우저에서 처리한다.
- Whisper 단어 타이밍은 음성에 근거한 값만 쓴다. 실패 단어를 균등 시간으로 메우지 않는다. 강제 정렬은 원문 정확도에 대한 독립 검증이 아니다.
- 기존 오디오 목록, 사용자가 받은 ZIP, 원본 음원, 오프라인 저장 자료를 소리 없이 덮어쓰거나 지우지 않는다. 신규 버전 생성은 별도 출력 폴더에서 검증한 뒤 공개 경로를 교체한다.
- 자동 검사 통과, 실제 Canvas 생성, 실제 청취, Android/iPhone 잠금 재생은 서로 다른 완료 항목이다.

AI에게 넘길 최소 지시문:

```text
manual.md와 ai-manifest.json을 먼저 읽고 소스 ZIP의 SHA-256을 확인한다.
현재 읽기 HTML, 원문, 배역표, TTS SCRIPT/INDEX, 장별 MP3 ZIP을 조사한다.
신규 제작인지 기존 사이트 추가인지 구분하고 아래 실행 경로를 따른다.
본문/ID/그림/어휘 보존, ZIP 완전성, 화자/voice/본문 해시, 음량 보정,
Whisper 근거 타이밍, 문단 경계, 카탈로그, 오프라인 해시를 검증한다.
배포 후 실제 공개 파일까지 대조하고 검증하지 못한 항목을 별도로 보고한다.
```

## 02. 제공 자료와 단일 기준 소스

공개 저장소의 `assets/gemini-canvas-tts/`는 Canvas 생성기, `assets/reader-pipeline/`은 읽기·오디오 연결 소스다. `assets/audiobook-template-source.zip`은 읽기 소스의 동일 바이트 압축본이다. 이 웹페이지의 `reproduction-source.zip`에는 그 둘과 실행 스크립트·문서·검증 자료를 함께 넣었다. 임의의 다른 웹페이지에서 오래된 HTML을 복사해 섞지 않는다.

| 경로 | 역할 | 실행 위치 |
| --- | --- | --- |
| scripts/init_workspace.py | 빈 작업공간에 읽기 소스와 tts/ 전개 | 스킬 저장소 |
| assets/gemini-canvas-tts/scripts/build.py | 장별 Canvas HTML·SCRIPT·INDEX·복사 사이트 생성 | 전개 후 프로젝트 |
| assets/gemini-canvas-tts/scripts/copy_site.py | 동일 템플릿으로 HTML 렌더링·복사본 해시 생성 | 생성기가 호출 |
| assets/gemini-canvas-tts/scripts/review_script.py | 검수 대본 HTML·Markdown 작성과 명시적 검토 기록 | 전개 후 프로젝트 |
| assets/gemini-canvas-tts/scripts/drama_contract.py | 고정 말투·억양, 원문 참조와 검수 지문 확인 | 생성기가 호출 |
| scripts/package_tts_audio.py | 생성 색인 + 개별 WAV/MP3 → 읽기 입력 ZIP | 스킬 저장소 |
| scripts/incremental_audio.py | 기존 읽기 본문과 장별 ZIP 검증·추가 배포 자료 생성 | 스킬 저장소 |
| scripts/level_incremental.py | 기존 화자 gain을 보존하며 새 음원 보정 | 스킬 저장소 |
| production/run_pipeline.py | 기본 1~29장·3권 프로필 전체 파이프라인 | 전개 후 프로젝트 |
| production/whisper_force_align.py | 실제 음성 기반 단어 시간 추출 | 전개 후 프로젝트 |
| production/paragraph_cuts.py | 문단 안/밖 trim 경계 계산 | 게시기가 호출 |
| production/clip-player.js | Web Audio 정밀 순차 재생 | 읽기 브라우저 |
| production/media-player.js | HTMLAudio·Media Session 호환 재생 | 읽기 브라우저 |
| production/audiobook.js | 장 선택·단어 강조·자동 스크롤 연결 | 읽기 브라우저 |
| production/landscape-reader.js / .css | 가로·전체화면·고정 삽화 | 읽기 브라우저 |
| production/offline-v2.js / install_offline_v2.py | 자료 다운로드·캐시·서비스워커 생성 | 브라우저 / 프로젝트 |

`production/` 경로는 `init_workspace.py`로 전개된 작업공간 안의 경로다. 스킬 저장소 루트에 바로 해당 폴더가 있는 것으로 해석하지 않는다. 상세 설명은 아래 부록 문서에 전문 수록했다.

## 03. 준비물, 환경과 폴더 구조

필수 입력은 권한 있는 원문, 정확한 장 구분, 읽기 HTML 또는 읽기 JSON, 고정 배역표, 검토한 TTS JSON이다. 이미 음성을 만들었다면 MP3 ZIP과 대응 SCRIPT/INDEX도 필요하다. 표지·삽화·어휘는 별도 입력이며 TTS 생성물이 아니다.

Python 3.12, Node.js, Git, FFmpeg 또는 imageio-ffmpeg, faster-whisper, PyAV, NumPy, BeautifulSoup4를 준비한다. 브라우저 검증에는 Playwright와 Chrome/Chromium이 필요하다. 잠금 파일은 검증 환경의 버전을 기록한 것이며 모든 OS·Python에서 설치된다는 보장이 아니다. Whisper 내부 정렬 API에 의존하므로 버전 변경 시 회귀검사한다.

```powershell
git clone https://github.com/kingspledu/audiobook-reader-skill.git
Set-Location audiobook-reader-skill
python -X utf8 scripts/validate_package.py
python scripts/init_workspace.py --out C:/work/my-audiobook
Set-Location C:/work/my-audiobook
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r docs/requirements-audiobook-full-lock.txt
.venv/Scripts/python.exe -m pip install playwright
.venv/Scripts/python.exe -m playwright install chromium
.venv/Scripts/python.exe -c "from huggingface_hub import snapshot_download; snapshot_download('Systran/faster-whisper-base')"
```

이후 `python`은 위에서 준비한 가상환경의 Python을 뜻한다. PowerShell에서는 `.venv/Scripts/python.exe`를 명시하거나 가상환경을 활성화한다. 네트워크 모델 준비는 한 번 필요하며 분석 스크립트는 `local_files_only=True`로 로드한다. 캐시가 없으면 실패하므로 숨겨서 모델이나 API를 바꾸지 않는다.

```text
skill-repository/                  # 배포용 소스, 책 콘텐츠를 만들지 않음
my-audiobook/                      # 신규 또는 증분 분석 작업공간
  book.json                       # 읽기용 입력
  tts-book.json                   # 검토한 TTS용 입력
  tts/                            # Canvas 생성기와 템플릿
  output/                         # HTML, SCRIPT, INDEX, code-copy/
  public-tiger/tts zip/            # 기존 전체 파이프라인의 입력 호환 경로
  production/                     # 분석·정렬 소스
    audiobook/                    # 내부 작업 JSON·보고서·정렬 캐시
  story-reader/                   # 신규 사이트 또는 증분 분석용 스냅샷
reader-release/                   # 실제 공개 읽기 저장소, 증분 방식의 목적지
  volume-3/
    index.html
    audio/catalog.json
    audio/ch30/timing.json
    audio/ch30/clips/<name>_<sha12>.mp3
    offline-manifest.json
    sw.js
```

`C:/work/...`는 예시다. 경로를 작업 환경에 맞게 바꾸고 공백이 있으면 따옴표로 감싼다. 다운로드 ZIP을 코드나 음성으로 위장한 파일과 혼동하지 않도록 확장자를 표시한다. `.crdownload`·`.tmp`는 다운로드 완료 음원이 아니다.

## 04. 읽기 HTML을 먼저 만드는 이유와 입력 계약

오디오는 본문의 문장 ID와 단어 순번을 참조한다. 본문이 뒤늦게 재분할되면 타이밍이 다른 문장을 가리킨다. 따라서 원문 순서·문단·문장·ID를 먼저 확정한다. PDF 스캔은 파일 페이지 순서와 인쇄 쪽수를 분리해 목록을 만들고 좌우 뒤바뀜·중복·누락·OCR 의심 문자를 확인한다. 제목·쪽수·목차·메뉴를 본문으로 섞지 않는다. 원문이 중간 장에서 끝났다면 완결본이라고 표시하지 않는다.

기본 읽기 JSON 구조:

```json
{
  "book_id": "my-reader",
  "title": "My Reader",
  "language": "en",
  "chapters": [{
    "number": 1,
    "title": "Chapter 1",
    "paragraphs": [{
      "image": "art/scene-001.webp",
      "alt": "The speaker pauses beside an open window.",
      "sentences": ["I stop by the window. ", "The street is quiet."]
    }]
  }],
  "vocabulary": [{"term": "quiet", "meaning": "조용한"}]
}
```

```powershell
python production/build_reading_html.py --input book.json --output story-reader --assets .
Set-Location story-reader
git init
git add -- index.html .nojekyll volume-1 volume-2 volume-3
git -c user.name=Builder -c user.email=builder@example.invalid commit -m "Create reviewed reading HTML before audio integration"
Set-Location ..
```

현재 기본 생성기는 영어·3권·1~29장 전용이다. 30장 이후의 새 사이트를 이 명령으로 만든다고 안내하면 안 된다. 이미 있는 이후 장은 아래 증분 경로로 연결할 수 있다. 새로운 책이 29장을 넘으면 `build_reading_html.py`의 장 범위, 권 매핑과 다른 고정 범위를 프로젝트 설정에 맞춰 변경하고 새 프로필을 검증한다. TTS 생성기는 장 수가 같게 제한되지 않는다.

핵심 DOM 계약:

```html
<section class="chapter" id="chapter-030">
  <figure><img src="assets/scene-001.webp" alt="Scene description" loading="lazy"></figure>
  <div class="story-text" id="chapter30-p0001" data-paragraph="true">
    <span class="reading-sentence" data-sentence="chapter30-p0001-s1">I stop by the window. </span>
    <span class="reading-sentence" data-sentence="chapter30-p0001-s2">The street is <button class="vocab-word" data-vocab="v0001">quiet</button>.</span>
  </div>
</section>
```

문장 ID는 페이지에서 유일해야 한다. 어휘 버튼의 실제 단어도 본문 텍스트에 포함된다. 하이라이트용 span을 만들 때 버튼을 지우거나 버튼 라벨을 중복 토큰화하지 않는다. 음성 추가 전후 `(sentence_id, textContent)` 배열, 문단 순서, 그림 src와 어휘 JSON을 비교한다. 공백·인용부호·대시를 무작정 정규화해 원문 보존 검사에 통과시켜서는 안 된다. 영문 단어 매핑에서만 별도 정규화 규칙을 사용한다.

## 05. 화자·성우·문장별 연기 설계

제작 순서는 원문·ID 확정 → 배역 프로필 → 연기 대본 → 검수 대본 확인 → TTS HTML → 대표 발화 청취 → 전체 생성 → 음량·Whisper → 읽기 배포다. 원문 낭독에서 ‘오디오 드라마 대본’은 원문과 별도의 연기 메타데이터를 뜻한다. 본문의 문장을 다시 쓰거나 묘사를 삭제해 대사로 바꾸지 않는다.

원문과 인물 관계를 읽어 narration / dialogue / monologue를 판별한다. 따옴표만으로 대사를 분류하거나 가장 가까운 이름으로 화자를 고르지 않는다. 회상·인용 속 이야기·전화 상대·한 문단 내 화자 변경을 점검한다. 1인칭 관찰은 주인공의 목소리이며 이름 없는 별도 전지적 나레이터를 자동 추가하지 않는다.

각 문장에 다음 여섯 항목을 작성한다. 같은 추상 문구를 전 문장에 복제하면 구조 검사는 통과할 수 있어도 연기 품질은 보장하지 못한다.

| design 키 | 작성할 정보 | 실행 가능한 지침의 예 |
| --- | --- | --- |
| addressee_intention | 누구에게 무엇을 얻으려 하는가 | 문 안의 사람에게 응답을 청한다. 마지막 질문은 재촉하지 않는다. |
| outer_inner | 겉감정과 숨기는 의도 | 예의를 지키려는 표면 아래 거절당할까 머뭇거린다. |
| pivot | 변화하는 실제 단어·위치 | but 앞에서 짧게 멈추고 뒷절의 첫 동사부터 속도를 회복한다. |
| prosody | 속도·음량·강세·말끝·멈춤 | 첫 절은 보통 음량. 마지막 단어를 줄이지 않고 작지만 또렷하게 닫는다. |
| nonverbal | 필요 여부·근거·위치·횟수·강도 | 추가 비언어음 없음. 긴장은 첫 단어 앞의 짧은 무음으로 표현한다. |
| continuation | 다음 문장으로 이어질 정서·호흡 | 결심을 유지하며 같은 문단의 다음 관찰로 곧바로 이어 간다. |

웃음·한숨·기침을 문장마다 넣지 않는다. 원문에 없는 울음·비명·음악 등의 사건을 만들지 않는다. 묘사된 행동이 앞뒤 어느 인물의 발화에 적용되는지 `cue_links`로 근거를 잇는다. 연기 지시나 화자 라벨을 낭독 본문에 넣지 않는다. 검증되지 않은 효과음 태그를 특정 모델의 공식 기능처럼 쓰지 않는다.

독백은 나직한 정상 발성으로 원음을 생성한다. 과한 속삭임·ASMR·숨소리를 피한다. 짧은 echo/reverb는 생성 후 독백에만 적용하고 narration/dialogue는 dry로 둔다. 실제 DSP 계수는 포함된 템플릿과 `runtime-and-download.md`가 기준이며 임의로 전 장에 잔향을 적용하지 않는다.

배역별 `speech_profile`에는 language, accent, intonation, pace_baseline, pronunciation, avoid를 둔다. 원문과 배역에 맞춰 지정하며 특정 출신 인물의 억양을 모두 제거하는 공통 금지 규칙으로 만들지 않는다. 의도한 다언어 발화나 장면별 연기 변화와 예기치 않은 억양 변경을 구분한다. 이 프로필은 고정 persona와 함께 자연어 프롬프트에 전달한다. 모델의 새 API 옵션이나 공식 효과음 태그가 아니다. 설정을 고정했다고 실제 소리의 일관성이 보장되는 것은 아니다.

## 06. TTS 입력 JSON과 검토 차단

아래는 구조 설명용 한 문장이다. 실제 사용자는 배역·앞뒤 문맥·검토 근거를 자신의 원문에 맞춰 작성한다. `confirmed`를 복사해 채우는 것은 검토가 아니다. 신규 제작의 전체 창작 예제는 전개된 프로젝트의 `tts/assets/dramatic-example.json`이다. 공개 웹페이지의 검수 대본 예제에서 본문·연기 지시·배역을 나누어 볼 수 있다.

```json
{
  "title": "My Reader", "prefix": "MYBOOK", "revision": "V01",
  "language": "en-US", "execution_mode": "canvas-host", "production_contract": "dramatic-tts-2",
  "model": "gemini-2.5-flash-preview-tts",
  "editorial_status": "reviewed", "detailed_performance_required": true,
  "cast": {"narrator": {"name": "Narrator", "voice": "Charon", "persona": "Clear, restrained, normally voiced first-person narrator.", "speech_profile": {"language": "en-US", "accent": "Consistent General American English for this example.", "intonation": "Restrained, clearly resolved phrases.", "pace_baseline": "Conversational with clear consonants.", "pronunciation": [], "avoid": ["Unplanned dialect switches.", "Whisper or invented nonverbal events."]}}},
  "chapters": [{"number": 1, "title": "Chapter 1", "segments": [{
    "scene_id": "C01_P001", "cast_id": "narrator", "kind": "narration",
    "sentence_id": "p0001-s1", "paragraph_id": "p0001",
    "context_before": [], "context_after": [], "text": "I stop by the window.",
    "performance": {
      "sentence_persona": "Pauses to observe before acting.", "cue_links": [],
      "design": {
        "addressee_intention": "Bring the listener to the window.",
        "outer_inner": "Still outwardly, alert to the quiet street.",
        "pivot": "Lightly emphasize window; no emotional reversal.",
        "prosody": "Normal pace; small pause after stop; finish window clearly.",
        "nonverbal": "None; no invented breath, sigh or laugh.",
        "continuation": "Keep the observational tone for the next sentence."
      }
    },
    "review": {
      "attribution": "confirmed", "classification": "confirmed", "performance": "confirmed",
      "speaker_pass": "confirmed", "cue_pass": "confirmed", "continuity_pass": "confirmed",
      "evidence": "Original example authored for this manual; first-person observation has one narrator.",
      "sentence_boundary_evidence": "One complete sentence ending in a period."
    }
  }]}]
}
```

`sentence_contract.py`는 ID·문맥 배열·문장별 persona·명시적인 cue_links·여섯 연기 항목·여섯 검토 상태와 근거를 확인한다. 미검토·누락·복수 문장 의심 경계는 실패한다. 약어·소수·인용부호 등은 자동 규칙만으로 완전 판정할 수 없어 의미 검토가 필요하다. 생성기는 배역 누락을 조용히 대체하지 않는다.

`drama_contract.py`는 문장 ID의 전체 유일성, 실제 앞뒤 참조와 순서, 장 경계의 이웃 문장, 원문에 실제 존재하는 cue_text, 적용 대상 배역을 추가 검사한다. 생성된 장별 HTML에는 ID만 남기지 않고 참조 문장의 본문·화자·발화 종류를 포함한다. 다른 장의 문맥도 원래 본문 순서대로 유지한다. 구조 검사만으로 행동 묘사가 실제로 누구를 가리키는지 증명하지는 못하므로 편집 검토는 계속 필요하다.

기존 `assets/example-book.json`과 `examples/reviewed-tts-book.json`은 이전 문장 계약의 호환 예제다. 기존 자료를 읽거나 검증하는 경로는 유지하지만, 말투 프로필과 사전 대본 검수까지 통과한 신규 규약이라고 표시하지 않는다. 신규 제작은 `dramatic-example.json`과 아래 검수 절차를 따른다.

## 07. 장별 TTS HTML과 코드 복사 페이지 생성

전개된 프로젝트의 `tts/assets/dramatic-example.json`을 `tts-book.json`으로 복사한 뒤 실제 입력으로 편집한다. 먼저 검수용 대본을 생성한다.

```powershell
python tts/scripts/review_script.py prepare tts-book.json --out script-review
```

`script-review/DRAMA_SCRIPT.html`과 `.md`에서 낭독 본문, 배역의 고정 말투·억양, 여섯 연기 항목, 앞뒤 화자·발화, 행동 근거, 미검토 상태를 확인한다. 이 파일은 음성을 생성하지 않는다. 원문을 고치면 입력 JSON을 고치고 prepare를 다시 실행한다. 미확정 항목은 대본에서 표시되며 다음 단계가 차단된다. 검토한 작업자 또는 AI는 자신이 확인한 근거를 기록한다. 아래 이름·메모는 실제 검토 내용으로 바꾼다.

```powershell
python tts/scripts/review_script.py approve tts-book.json --out script-review --reviewer "실제 검토자 이름" --note "원문·화자·배역 프로필·행동 근거·문장별 연기·문단 연결을 확인한 구체적인 근거"
python tts/scripts/build.py tts-book.json --review script-review/REVIEW_RECEIPT.json --out output
node tts/scripts/verify.cjs output
python tts/scripts/copy_site.py --chapters output --out output/code-copy
node tts/scripts/verify_site_episodes.cjs output/code-copy
```

approve는 누락 검토를 confirmed로 바꾸거나 화자를 추측해 채우지 않는다. 기존 검토 항목이 통과한 원본에 검토자의 명시적 진술을 연결한다. 검수 기록은 원문의 객관적 진실을 자동 인증한 증명서가 아니다. 본문·연기·배역·억양 등 입력이 바뀌면 기존 검수 지문이 맞지 않아 HTML 생성이 차단된다. 검수 화면 파일이 변경돼도 approve를 거부한다. Canvas 실행 화면의 대본 편집에서 본문이나 프로필을 바꿔도 생성이 차단된다. HTML 파일 자체를 수작업 수정해 검수를 우회하지 않으며, 배포 전 원본 SCRIPT/INDEX와 최종 HTML을 다시 대조한다.

장별 HTML 안에는 그 장의 전체 `originalEpisode` JSON이 포함되어야 한다. 파일 경로나 외부 JSON 링크만 복사해 Canvas에서 가져오게 만들지 않는다. 외부 라이브러리를 사용하는 현재 템플릿의 네트워크 요구와 본문 자체가 포함되는 것은 다른 사항이다.

파일명 규칙은 생성기를 그대로 따른다. 장·버전·0부터 시작하는 발화 순서·장면·배역을 보존한다. MP3는 WAV의 stem에 확장자만 바꾼다.

아래 MYBOOK/V01은 형식 설명이다. 제공된 신규 창작 예제는 DRAMA/V02를 사용하므로 실제 다운로드 이름은 입력 prefix와 revision을 기준으로 확인한다.

```text
MYBOOK_C01_V01_GEMINI_CANVAS_TTS.html
MYBOOK_C01_V01_SCRIPT.json
MYBOOK_AUDIO_INDEX_V01.json
MYBOOK_AUDIO_INDEX_V01.csv
MYBOOK_C01_V01_0000_C01_P001_NARRATOR.wav
MYBOOK_C01_V01_0000_C01_P001_NARRATOR.mp3
MYBOOK_C01_V01_MP3.zip
MYBOOK_C01_V01_MP3_INDEX.json
```

기본 순서는 0000부터다. 제목·화자명에 한글이나 공백이 있어도 파일 식별자는 생성기의 ASCII token 규칙을 따른다. CSV는 UTF-8 BOM으로 저장해 스프레드시트 열기 시 깨짐을 줄인다. JSON/HTML은 UTF-8로 유지한다. 셸을 거쳐 문서를 작성하다 한글이 `?`로 바뀌면 원문 파일에서 다시 생성한다. HTML 엔티티를 두 번 인코딩해 `&#...;`가 화면에 보이게 만들지 않는다.

복사 페이지는 `output/code-copy/` 전체를 배포한다. 복사 버튼은 선택한 HTML의 응답 상태·바이트 수·SHA-256을 확인한 뒤 실제 HTML 문자열을 Clipboard API로 복사한다. 거부되면 수동 복사 영역을 제공한다. 경로 문자열, manifest 전체, 다른 장 HTML, 404 HTML을 복사하면 실패다. 동일한 `canvas-template.html`과 `render_episode()`를 사용하므로 스킬 생성본과 복사 대상의 바이트 일치를 검사할 수 있다. 브라우저 복사 과정의 OS 줄바꿈 정규화는 별도 비교한다.

버전을 바꾸면 별도 출력 폴더에서 재생성·검증하고 새 경로를 배포한다. 검증된 새 버전이 준비된 뒤 이전 공개 생성본을 명시적으로 정리한다. 보관 ZIP·원문·분석 기준까지 glob으로 지우는 명령을 쓰지 않는다. 현재 모든 생성기가 이전 파일을 자동 삭제한다고 추정하지 않는다.

## 08. Gemini Canvas에서 음성 생성·재시도·MP3 ZIP 다운로드

복사 버튼으로 HTML 코드 전체를 복사해 Gemini Canvas 코드에 넣고 실행한다. 일반 브라우저에서 파일을 연 것과 Canvas 실행은 다르다. 기본 모델 식별자는 제작 이력의 2.5 TTS를 보존한다. 지원 모델이 바뀌면 호스트에서 실제 응답을 시험하고 입력·버전·배역·시험 결과를 함께 갱신한다. 외부 API 예제의 모델 지원이 Canvas 무키 실행을 보장하지 않는다.

첫 한 문장의 응답에 `inlineData` 음성 데이터, 샘플레이트와 유효 PCM/WAV가 있는지 확인한다. 생성 실패가 `200 OK` 빈 응답으로 올 수도 있으므로 HTTP 상태만 성공 조건으로 삼지 않는다. `API key` 입력이나 서버 프록시로 우회하지 않는다.

주 동작은 **전체 생성 후 MP3 ZIP 다운로드**다. 미생성·실패 구간을 순서대로 처리하고 제한 횟수 재시도한다. 성공 음성을 브라우저에 보관하고 문장별 MP3로 변환한 후 ZIP 하나를 요청한다. 여러 WAV를 동시에 자동 다운로드하지 않아 Chrome 안전 확인·다운로드 제한에 걸릴 가능성을 줄인다.

실패 시 성공한 구간은 재사용하되 원문·배역·voice·연기 지문이 같은지 확인한다. 실패한 구간만 다시 생성한다. 남은 실패가 있으면 PARTIAL ZIP과 missing 목록을 명확히 표시한다. PARTIAL ZIP을 완성 음원처럼 읽기 사이트에 배포하지 않는다.

진행률은 성공·실패·현재 요청·총 구간·재시도·인코딩·ZIP 단계로 나눈다. 예상 시간은 실제 완료 요청의 최근 평균과 남은 수로 계산하고 API 대기·재시도 때문에 변할 수 있음을 표시한다. 다운로드 요청 이벤트는 운영체제 저장 완료 확인이 아니다. 파일의 실제 완료와 ZIP CRC를 나중에 검사한다.

브라우저 저장소는 임시 작업 공간이다. 새로고침·저장소 정리·다른 Canvas origin·모델 변경으로 자료가 사라질 수 있다. IndexedDB·캐시·메모리 중 실제 사용하는 저장 방식을 템플릿에서 확인하고 성공 ZIP을 로컬에 보관한다. 장별 ZIP을 먼저 요청한 뒤 다음 장으로 넘어가는 전체 실행기에서도 OS 저장 완료를 관찰했다고 말하지 않는다. 현재 기본 산출물은 장별 HTML이며 별도 전체장 실행기를 자동 포함한다고 추정하지 않는다.

WAV는 PCM이므로 크다. 브라우저 MP3 인코딩 후 ZIP으로 묶되 MP3 자체는 이미 압축되어 ZIP 크기 감소가 크지 않을 수 있다. 목표는 다중 다운로드를 한 번으로 줄이고 개별 파일·색인을 함께 전달하는 것이다. 이 ZIP은 음성 합본이 아니다.

## 09. ZIP 입고·색인 계약·기존 파일 확인

입력 ZIP 원본의 이름·바이트 수·SHA-256·장·버전·구간 수를 기록한다. 동일 장의 다른 이름 ZIP이 있으면 실제 해시와 색인을 비교한다. `(1)` 파일을 새 버전으로 추측하지 않는다. 파일명이 같아도 내부 음원이 달라질 수 있다.

```json
{
  "schema": "mp3-zip-index-1", "chapter": 30,
  "complete": true, "missing": [],
  "segments": [{
    "order": 0, "filename": "MYBOOK_C30_V01_0000_C30_P001_NARRATOR.mp3",
    "speaker": "Narrator", "voice": "Charon", "kind": "narration",
    "text": "I stop by the window.",
    "text_sha256": "SHA256_OF_EXACT_UTF8_TEXT"
  }],
  "audioListeningVerified": false
}
```

예시의 해시는 설명용이므로 실제 텍스트의 SHA-256으로 바꿔야 한다. 최신 템플릿이 생성하는 추가 필드는 보존한다. 색인의 voice·text·speaker가 검토한 SCRIPT와 같은지 대조한다. 이름에서 추측한 화자보다 색인과 검토 대본의 대응을 우선한다.

ZIP 검사 항목: CRC, 중복 member, 대소문자만 다른 충돌, 경로 이탈, 완전성, missing 빈 배열, order 0부터 연속, 중복 파일명, 색인에 없는 MP3, 없는 음원 참조, text SHA, SCRIPT 문장·화자·voice·kind, 전체 디코딩 가능 여부. 압축 해제 크기를 제한한다. ZIP 경로를 그대로 `extractall()`해 프로젝트 밖에 쓰지 않는다.

Canvas의 `audio-index-1`과 읽기용 `mp3-zip-index-1`은 별도 규격이다. 이미 완전한 MP3 ZIP이면 재포장할 필요 없다. WAV/MP3만 받은 경우 스킬 루트에서 아래 변환기를 쓴다.

```powershell
python scripts/package_tts_audio.py --index C:/work/my-audiobook/output/MYBOOK_AUDIO_INDEX_V01.json --audio-dir C:/work/downloaded-audio --out "C:/work/my-audiobook/public-tiger/tts zip"
```

WAV만 있으면 파일별 192k MP3로 변환한다. 합본을 다시 시간으로 임의 분할하지 않는다. 다운로드 파일이 실제 WAV인지 헤더를 확인한다. 확장자만 MP3로 바꿔서는 변환되지 않는다. `.crdownload`·미완성 ZIP·무음·비정상 길이는 원인을 해결한 뒤 진행한다.

## 10. 경로 A: 새 프로젝트 전체 파이프라인

기본 1~29장·3권·영어 프로필에 맞고 읽기 HTML이 이미 검토된 새 프로젝트에서 사용한다. ZIP은 `public-tiger/tts zip/`에 둔다. 실수로 다른 책 ZIP을 함께 두지 않는다.

```powershell
# PROJECT_ROOT에서 실행
python production/run_pipeline.py
python production/validate_reader_audio.py
python production/validate_audio_assets.py
python production/prepare_audio_release.py
```

실행 순서: 캐시 입력 지문 확인 → ZIP 본문 매핑 → 레벨 측정 → 첫 화자 기준 생성 → 개별 MP3 보정 → Whisper 정렬 → timing/catalog → 가로 공통 모듈 → 오프라인 manifest → 자산 검증. 배포는 별도다.

캐시는 음원·본문·speaker·order·gain·코드·의존성·모델 해시를 포함한다. 같은 파일명의 새 음원을 이전 정렬로 재사용하지 않는다. 정렬이 이웃 발화에 의존하므로 영향받은 장 전체를 다시 정렬한다. 기존 파일을 백업하고 재사용 근거를 보고한다.

`prepare_audiobook.py`를 단독 실행하면 기존 원본 파일을 덮어쓰지 않는 과거 동작이 있다. 따라서 전체 경로에서는 `cache_guard.py`를 생략하지 않는다. 기존 운영 사이트에서 새 ZIP만 가지고 `publish_audiobook.py`를 실행하면 작업 폴더에 없는 이전 장의 catalog가 빠질 수 있다. 아래 증분 경로를 사용한다.

## 11. 경로 B: 기존 사이트에 새 장 ZIP만 추가

이 경로는 기존 읽기 DOM과 공통 재생 모듈이 설치된 사이트를 전제로 한다. 30장 이후에도 사용할 수 있으며 장→권은 명시 인자로 받는다. 현재 분석 파일 glob은 두 자리 장 번호이므로 1~99장까지다. 이미 오디오가 있는 장의 교체는 기본 차단한다. 기존 본문을 재생성하지 않고, catalog의 다른 장과 offline-manifest의 기존 자료를 보존한다.

먼저 새로운 빈 분석 작업공간을 만들고 기존 사이트 저장소를 따로 준비한다. 공개 사이트 전체를 분석 폴더로 복사할 필요는 없다. prepare가 해당 권의 HTML 스냅샷과 입력 음원만 보관한다.

```powershell
# 스킬 저장소에서; 작업마다 다른 빈 staging 폴더를 쓴다.
python scripts/init_workspace.py --out C:/work/import-ch30
python scripts/incremental_audio.py prepare --project C:/work/import-ch30 --site C:/work/reader-release --volume 3 --chapter 30 --zip C:/work/inbox/MYBOOK_C30_V01_MP3.zip --script C:/work/tts-output/MYBOOK_C30_V01_SCRIPT.json
```

`--script`는 기존 대본이 없을 때 생략 가능하지만, 이 경우 배역·voice를 검토 대본과 대조했다는 주장을 해서는 안 된다. 운영 제작에는 대응 SCRIPT를 제공한다. prepare는 본문 전체의 영어 단어열과 음성 색인의 단어열이 정확히 같은지 확인한다. 자동 유사도 정렬로 빠진 본문을 숨기지 않는다. 다르면 원문·중복·누락·다른 버전·장 제목 혼입을 먼저 해결한다.

```powershell
# 분석 작업공간에서; 기존 장의 음원은 이 폴더에 넣지 않는다.
Set-Location C:/work/import-ch30
python production/measure_new_clips.py
```

기존 책의 `normalization-report.json`을 내부 제작 기록에서 준비한다. 공개 웹에는 화자 기준 보고서가 반드시 있는 것이 아니므로 자동으로 내려받을 수 있다고 가정하지 않는다. 기존 gain을 모르면 임의로 모든 화자 기준을 재정의하지 않고, 현재 공개 음원을 샘플 측정해 기준을 복원·검토한다.

```powershell
# 스킬 저장소로 돌아와 실행한다.
python scripts/level_incremental.py --project C:/work/import-ch30 --baseline C:/work/internal/normalization-report.json
```

첫 음성 묶음이어서 기존 기준이 없을 때만 `--baseline`을 생략한다. 새 화자의 0.8초 이상 발화 샘플이 없으면 실패하므로, 검토한 기준 샘플을 확보한다. 이전 화자의 gain은 보존하고 신규 화자만 기존 target에 맞춰 감쇄한다.

```powershell
Set-Location C:/work/import-ch30
python production/whisper_force_align.py --chapter 30
# 스킬 저장소에서 실행한다. publish는 로컬 파일을 준비하며 GitHub에는 올리지 않는다.
python scripts/incremental_audio.py publish --project C:/work/import-ch30 --site C:/work/reader-release --chapter 30
```

두 블록 사이에는 실행 위치를 실제로 변경해야 한다. 모든 명령을 한 폴더에서 그대로 실행하지 않는다. `--project`와 `--site`는 서로 다른 폴더다. 여러 장이면 각각 prepare를 하고 레벨 측정·보정을 함께 수행할 수 있다. Whisper는 `--chapter`를 생략하면 모든 준비된 장을 처리하고, publish는 장별로 수행한다.

증분 publish는 원본과 일치하는 정렬 SHA, 타이밍 개수·범위, 보정본 디코딩과 길이, 문단 경계, 검토 필요 표시를 검사한다. 공개 MP3 이름에 내용 해시 12자리를 추가해 같은 URL의 오래된 오프라인 음원과 충돌을 줄인다. 신규 timing·MP3·catalog·offline-manifest만 추가하고 `stage-ch30.txt`와 `release-ch30.json`을 만든다. 기존 SW와 index를 바꾸지 않으므로 런타임 자체 업데이트가 필요한 경우에는 별도 절차로 처리한다.

기존 index에 수동으로 작성된 ‘오디오 준비 중’ 등의 안내문이 있으면 새 catalog와 충돌하는지 별도로 검토한다. 이 문구는 일반적인 본문 파서가 임의로 바꾸지 않는다. 게시 후 본문 이외 안내를 수정했다면 offline-manifest의 index 해시·bytes도 다시 계산하고 index와 manifest를 stage 목록에 추가한다. 본문과 ID 보존 검사는 그대로 유지한다.

경고: 이 도구의 로컬 publish는 디렉터리 전체의 원자적 교체가 아니다. 최종 release 사본에서 실행하고 실패하면 변경 목록을 검토한 뒤 원래 사본으로 되돌린다. 검증 후 하나의 Git 커밋으로 배포한다. 이미 공개된 장의 수정은 기존 timing·catalog·보정본·입력 지문을 백업하고 대본 및 실제 음원 변경을 확인한 후 명시적인 교체 작업으로 수행한다. 차단 조건을 제거하고 덮어쓰지 않는다.

## 12. 화자별 음량 보정의 정확한 의미

실제 사용 방식은 LUFS 목표를 문장마다 맞추는 강한 자동 음량 조절이 아니다. 음성 활성 구간의 RMS dBFS를 측정하고 화자별 중앙값 기준으로 상수 gain을 적용한다. 같은 화자의 작은 말·큰 말·감정 대비를 유지한다. 문장마다 제각각 gain을 주거나 압축·노이즈 게이트·무음 삭제·재속도 처리를 하지 않는다.

```text
speech_rms_db = 20 * log10(sqrt(mean(speech_samples ** 2)))
speaker_baseline = median(eligible_clip_speech_rms_db)
first_target = min(-20.0, min(speaker_baselines) - 0.1)
new_speaker_gain_db = min(0, existing_target - new_speaker_baseline)
sample_out = sample_in * 10 ** (speaker_gain_db / 20)
```

샘플레이트는 원음 기준, 단일 채널 MP3는 192000bps로 저장한다. 분석 시 24kHz로 리샘플링하는 것과 업로드 MP3의 샘플레이트는 구분한다. 감쇄만 해도 인코더 재구성 피크와 길이 변화를 확인한다. 디코딩 실패·무음·피크 초과·예상 길이 차이·화자별 중앙값 잔차를 보고한다. 청취 편안함은 실제 청취로 추가 확인한다.

증분 음량 보정 도구는 모든 출력 파일을 다시 디코딩해 길이·샘플 수·peak·실제 gain을 확인한다. 같은 화자의 중앙값에서 기본 6dB 이상 차이 나는 발화는 청취 검토 대상으로 기록한다(`--outlier-db`로 변경 가능). 이 값은 표준 음량 판정 기준이 아닌 이상 후보 탐지용이다. 감정 표현 때문에 큰 문장까지 자동으로 같은 크기로 맞추지 않는다. 청취 후 재생성이 필요한 실패와 의도된 강약을 구분한다.

무음에 가까운 측정값이나 잘못된 활성 구간을 화자 기준에 포함하지 않는다. 현재 증분 도구는 원본 음성 RMS가 -80dBFS 미만이거나 출력 peak가 1e-5 이하이면 실패 처리한다. 이는 음성 파일 입고 오류를 찾는 보수적 운영 값이며 표준 청감 음량 기준은 아니다. 목표 음량을 무음 파일에 맞춰 전체를 감쇄하는 일을 막는다.

기존 원본은 내부 보관하고 공개에는 `clips/` 보정본만 stage한다. ZIP 재압축·재인코딩을 반복하지 않는다. 원음이 바뀌면 파일 해시·레벨·정렬·timing·manifest를 갱신한다. gain만 바뀌어도 보정 MP3의 새 해시 경로를 사용한다.

`render_audiobook.py`는 decode/bounds 헬퍼를 제공하지만 과거 main은 장 합본을 만든다. 최신 개별 MP3 경로에서는 **이 파일의 main을 실행하지 않는다**. 측정기가 헬퍼를 import하는 것은 합본 생성이 아니다.

## 13. Whisper 단어 타이밍과 강제 정렬

현재 기준은 faster-whisper base, CPU int8, 고정된 의존성이다. 원본 MP3를 16kHz로 디코딩하고 약 28초 이하 그룹에 0.2초 구분 무음을 더한 뒤 cross-attention DTW 정렬을 수행한다. 이는 검토한 transcript를 조건으로 시간을 추정하는 forced alignment다. 음성의 실제 문구를 독립적으로 재인식해 원문을 증명한 시험이 아니다.

그룹 시간은 각 MP3의 원본 시간으로 환산한다. 영어 토큰 규칙은 `[A-Za-z0-9]+(?:['’][A-Za-z0-9]+)*`이며 비교 시 소문자와 곧은 apostrophe를 사용한다. 이 규칙을 일본어·한국어에 그대로 적용하지 않는다. 정확 본문 보존 해시에는 이 정규화를 적용하지 않는다.

근거 있는 일치 단어만 `start/end`를 기록한다. 확률 기준과 양의 길이, 클립 범위를 검사한다. 불확실한 값은 null로 남기고 문장 강조로 대체한다. 말이 빠르다고 단어 시간을 원문 길이 비례로 쪼개어 채우지 않는다.

예상보다 긴 29.5초 초과 발화는 처음 30초만 분석하지 않는다. 전체 구간 ASR word_timestamps 경로를 사용하고 review_required로 표시해 원음·색인의 일치를 재검토한다. 신규 한 문장 음원에 이런 파일이 나오면 대본이 실제로 여러 문장인지, 실패 응답인지, 다른 파일이 들어왔는지 조사한다.

캐시 키에는 MP3 SHA·원문 SHA·배역·순서·정렬 코드·모델·의존성을 포함한다. 현재 정렬 스크립트를 직접 쓰면 파일명 기반 캐시가 남을 수 있으므로 경로 A는 cache_guard를, 경로 B는 빈 staging 작업공간을 사용한다. 같은 filename만 보고 오래된 aligned JSON을 재사용하지 않는다.

## 14. 문장·단어 매핑과 timing.json 계약

색인의 전체 spoken token 순서와 읽기 본문의 token 순서를 대조한다. 반복된 문장을 문자열 하나로 찾아 첫 위치에 연결하면 잘못된 하이라이트가 된다. 장 안에서 순서대로 매핑하고 `(sentence_id, word_index)`를 각 발화의 단어에 저장한다. 어휘 버튼·문장 내 인라인 요소의 textContent를 한 번만 센다.

공개 timing의 최소 구조:

```json
{
  "chapter": 30, "duration": 4.7, "timing_coverage": 0.8,
  "engine": "faster-whisper/base/int8",
  "method": "Whisper alignment; independent MP3; browser-only cuts",
  "segments": [{
    "src": "audio/ch30/clips/segment_012345abcdef.mp3",
    "order": 0, "speaker": "Narrator", "sentences": ["chapter30-p0001-s1"],
    "original_duration": 2.5, "trim_start": 0.0, "trim_end": 2.2,
    "duration": 2.2, "offset": 0.0,
    "words": [{"sentence": "chapter30-p0001-s1", "word": 0, "start": 0.18, "end": 0.27}]
  }]
}
```

이는 구조 설명용 일부 데이터다. duration과 coverage는 실제 전체 구간에서 재계산한다. `start/end`는 MP3 원본 시간이고 trim을 뺀 시간이 아니다. `offset`은 trim 적용 후 장 재생 시간이다. 현재 장 시간에서 원본 시간을 구할 때:

```text
source_time = (chapter_time - segment.offset) + segment.trim_start
chapter_time_of_word = segment.offset + word.start - segment.trim_start
segment.duration = segment.trim_end - segment.trim_start
next.offset = current.offset + current.duration
```

타임스탬프는 초, 레벨 파일 trim 값은 24kHz 샘플 수다. 단위를 섞지 않는다. 모든 segment의 words 수, sentence 존재 여부, word 인덱스 범위, 시간 역전·범위·정렬률, 합산 duration을 검사한다. coverage는 단어 시간의 채워진 비율이며 정확도 점수가 아니다.

`audio/catalog.json`은 장별 파일 수·재생 길이·word_timing_coverage·source_issues와 missing_chapters를 담는다. catalog에 추가하지 않으면 timing 파일을 올려도 장 선택에 안 나올 수 있다. 반대로 오디오 없는 본문 장은 읽기 가능 상태로 두고 듣기 가능이라고 표시하지 않는다.

## 15. 같은 문단의 컷 편집과 다른 문단의 쉼

화자가 달라도 문단이 같으면 앞뒤 음원의 경계 무음만 브라우저가 건너뛴다. 문단이 바뀌면 원음의 앞·뒤 쉼을 유지한다. 문단 ID의 유사 문자열이 아니라 실제 DOM 관계를 확인한다. 레거시 한 클립에 여러 문단이 있으면 왼쪽은 첫 문단, 오른쪽은 마지막 문단을 기준으로 한다.

활성 음성 구간은 24kHz 음원, 10ms 프레임의 RMS와 peak를 함께 사용한다. 무음으로 보이더라도 짧은 자음 transient가 있으면 보호한다. 시작 전 60ms, 끝 뒤 100ms 여유를 둔다. 첫 클립의 앞과 마지막 클립의 뒤를 일괄 제거하지 않는다.

```text
trim_start = measured_start / 24000   if previous.last_paragraph == current.first_paragraph else 0
trim_end   = measured_end / 24000     if current.last_paragraph == next.first_paragraph else original_duration
```

Web Audio 재생기는 각 MP3를 별도 디코딩한 뒤 같은 AudioContext 시계로 다음 시작을 예약한다. `setTimeout`과 `ended` 이벤트만으로 간격 0을 보장할 수는 없다. HTMLAudio 호환 모드는 trim 정보를 사용하더라도 이벤트·seek 지연으로 연결이 덜 정밀할 수 있다. 두 모드의 청취 경험이 완전히 같다고 보고하지 않는다. 업로드 MP3 자체의 길이는 유지한다.

## 16. 노래방 강조·본문 가림 방지·독서 위치

`audiobook.js`는 단어 text node를 `.audio-word`로 감싸며 기존 `.vocab-word` 버튼을 유지한다. 단어 시간에 맞춰 현재 단어를 표시하고 시간 없는 구간은 현재 문장을 강조한다. 어휘 클릭을 오디오 seek로 오인하지 않도록 이벤트를 분리한다.

자동 스크롤은 현재 문장 변경 시에만 실행해서는 안 된다. 긴 문장과 확대 글꼴에서는 현재 단어가 계속 화면 아래로 내려갈 수 있다. 매 하이라이트 업데이트마다 활성 단어의 rect, VisualViewport, 상단 실제 툴바 하단, 하단 오디오바 상단을 비교한다. 가로 모드는 오른쪽 pane의 보이는 영역을 기준으로 삼는다.

`tigerEnsureReadingVisible(sentence, word, pane)`와 `tiger-active-sentence` 이벤트를 공통 연결점으로 사용한다. 현재 단어가 안전 영역 밖이면 짧게 즉시 보정해 영역의 위쪽 약 30%에 놓는다. 전체 문장이 화면보다 클 때 문장 전체 높이로 위치를 맞추지 않는다. word가 없으면 실제 보이는 첫 텍스트 rect를 쓴다. 사용자가 따라가기 옵션을 껐으면 자동 이동하지 않는다.

페이지 확대·글꼴 변경·회전·가상 키보드·주소창 접힘·재생바 높이 변경·탐색 직후를 검증한다. 세로 창에서는 window, 가로 배치에서는 text pane이 스크롤 주체다. 단어장 카드와 진행선·이어 읽기 위치 저장을 지우지 않는다.

## 17. 휴대폰·태블릿 가로모드와 전체화면

가로는 왼쪽 삽화, 오른쪽 텍스트다. 현재 삽화는 다음 장면의 문장에 도달할 때까지 고정하고 다음 그림으로 세로 슬라이드한다. 본문을 복제해 두 개의 sentence ID를 만들지 않고 원래 article DOM을 오른쪽 pane으로 옮긴다. 이미지가 먼저 오고 해당 텍스트가 뒤따르는 순서가 장면 연결에 중요하다.

태블릿을 제외하는 작은 height 제한을 두지 않는다. 자동/분할/전체 레이아웃 수동 선택을 제공한다. 가로 배치와 브라우저 전체화면은 별개 상태다. 전체화면 버튼은 사용자 제스처에서 `requestFullscreen()`을 호출하고 `fullscreenchange`를 기준으로 실제 진입·종료를 표시한다. 거부·미지원은 안내하고 성공했다고 가정하지 않는다.

상단 장 선택·글꼴 설정은 얇은 접힘 메뉴에, 하단 오디오바는 한 줄로 둔다. 본문보다 큰 헤더나 시험 배너를 띄우지 않는다. 시험 도구 이름·장면 번호·테스트 안내는 독서 화면에 넣지 않는다. 글꼴 슬라이더 최대치는 가로 모드에서 102pt까지 허용하는 현재 구현을 따른다. portrait 글꼴 범위와 혼동하지 않는다.

iPhone Safari에서는 실제 API 지원에 따라 홈 화면 PWA 설치 안내가 필요하다. 주소창을 CSS로 강제로 숨길 수는 없다. fullscreen API 성공과 PWA standalone 실행을 구분한다. 회전 후 삽화·단어·스크롤·재생 위치를 유지하고 별도의 두 번째 플레이어를 만들지 않는다.

## 18. 전체 자료 다운로드·오프라인 캐시·삭제

사용자가 Wi-Fi 환경에서 자료 저장을 누르면 본문·CSS/JS·삽화·catalog·timing·보정 MP3를 사전 다운로드한다. 자동으로 모든 음성을 받지 않는다. 네트워크 API만으로 현재 연결이 안전한 Wi-Fi인지 확실하게 판정한다고 약속하지 않는다.

`offline-manifest.json`의 files, bytes, sha256는 실제 배포 파일과 일치해야 한다. `./`와 `index.html`이 같은 파일을 가리키는 기존 manifest에서는 항목별 bytes 합산 규약을 유지한다. 자기 자신 해시를 포함하는 순환 manifest를 만들지 않는다. 쿼리 버전 URL은 파일시스템 검사 때만 분리하고 브라우저 캐시 키 정책과 함께 검증한다.

완료 조건은 HTTP 성공·실제 바이트·SHA·캐시 저장까지다. 일부 실패·중단·재시도·용량 부족을 표시하고 실패 자료만 다시 받는다. 전체 삭제 버튼은 해당 책의 namespace만 삭제한다. 같은 origin의 다른 책 캐시나 사용자 파일을 일괄 삭제하지 않는다. 저장 용량 추정·persist 요청은 브라우저가 거절할 수 있다.

서비스워커는 HTTPS 또는 localhost에서 실행한다. `file://`로는 동일한 기능을 재현할 수 없다. MP3 seek에 필요한 Range 요청은 캐시된 전체 파일에서 올바른 206·Content-Range·Content-Length를 만들어야 한다. 조각 206을 전체 파일로 캐시하지 않는다. 416 범위 오류와 네트워크 없는 새로고침을 시험한다.

오디오 내용 해시가 바뀌면 파일 URL도 바꾼다. saved audio cache를 서비스워커 core 버전이 바뀔 때 모두 삭제하지 않는다. 셸 파일은 새 버전을 우선하고 저장 음성은 보존하는 정책을 검증한다. 카탈로그·본문·timing을 갱신한 뒤 마지막으로 manifest 해시를 계산한다. 수정 후 이전 해시 보고서를 재사용하지 않는다.

## 19. 백그라운드·화면 잠금·잠금화면 위젯

Media Session은 제목·아티스트·표지와 play/pause/previous/next/seek handler를 등록해 OS 재생 제어와 연결한다. 잠금화면 위젯을 웹페이지가 직접 그리는 것은 아니다. 기기·브라우저·OS의 미디어 정책이 표시 여부와 연속 재생에 영향을 준다. 현재 호환 모드는 HTMLAudio 기반이며 `?audioMode=media` 경로를 확인한다.

Screen Wake Lock은 화면이 어두워지거나 잠기는 것을 막는 요청이다. 사용자가 화면을 끈 뒤 오디오 프로세스를 영구 유지하는 기능이 아니다. 페이지가 보이지 않으면 해제될 수 있고 OS가 재생을 중단할 수도 있다. 서비스워커를 설치했다고 오디오를 계속 실행시킬 수는 없다.

Android Chrome·설치 PWA와 iPhone Safari·홈 화면 PWA를 각각 시험한다. 실제 잠금 5분 이상, 다음 MP3로 넘어감, 이어폰 버튼, 블루투스·전화 인터럽트, 다른 앱 전환, 오프라인, 저전력 상태를 확인한다. 데스크톱 Playwright 결과를 휴대폰 잠금 재생 성공으로 표시하지 않는다. 미지원 기기는 실패 안내와 재개 경로를 제공한다.

## 20. 삽화·어휘와 오디오 연결 보존

오디오 추가는 삽화와 어휘 편집을 제거하는 작업이 아니다. 장면 분할은 본문 의미 단위로 하고 삽화를 관련 텍스트 앞에 둔다. 이 작업에서 확정한 삽화 제작 정책은 **4×4 한 장에 16장면 생성 → 셀 분리 → 개별 웹 이미지로 삽입**이다. 다른 비율의 기본 스킬 예제를 그대로 적용하지 않는다.

인물별 캐릭터 시트와 기존 승인 삽화를 기준으로 얼굴·머리·나이·체격·의상·색을 고정한다. 장면마다 인물·행동·장소·감정·카메라 거리·시점·관련 문장 ID를 기록한다. 같은 장면 반복을 피하고 클로즈업·손·환경·반응숏을 의미가 있는 곳에 배치한다. 생성마다 16셀을 확인하고 잘못된 인물·관계·사건은 재생성한다. 미검토 이미지를 기준 시트로 삼지 않는다.

빈도는 사용자 최종 설정을 따른다. 3~4문장당 1장면을 초기 목표로 삼더라도 짧은 문장·문단에서는 장면 중복을 줄이고 실제 빈도 보고서를 만든다. 4×4 원본을 본문에 통째로 붙이지 않는다. 실제 셀 해상도·모바일 선명도를 확인한다. 그림 파일이 없는 no-image placeholder는 숨기되 빈 그림을 있다고 보고하지 않는다.

어휘는 문장 문맥의 뜻을 기록하고 해당 문장에 연결한다. 글꼴 확대·가로 pane 이동·단어 하이라이트 후에도 어휘 버튼과 패널이 작동해야 한다. 프린트형 페이지의 단어 박스는 관련 문장이 다음 페이지로 이동할 때 함께 이동하고 상단 정렬한다. 웹 오디오용 템플릿과 인쇄용 PDF 레이아웃을 동일하다고 취급하지 않는다.

## 21. 검증 순서와 완료 판정

검증은 한 번의 PASS 문구로 끝내지 않는다. 입력·생성본·새 폴더 재현·브라우저·배포본을 다른 층으로 검사한다. 오류를 고친 뒤 최종 파일로 해당 검사를 다시 실행한다.

| 층 | 필수 확인 | 증명하지 못하는 것 |
| --- | --- | --- |
| 편집 검토 | 원문 범위·누락/중복·문장 경계·화자·관계·여섯 연기 항목 | 실제 모델이 지시대로 연기했는가 |
| TTS 정적 검사 | JSON/HTML/INDEX 원문 SHA·voice·persona·파일명·JS 문법·템플릿 동일 | Canvas 음성 반환 |
| ZIP/음원 검사 | 완전성·해시·디코딩·길이·원본 보존·gain·무음·피크 | 사람이 편안하게 들리는가 |
| Whisper 검사 | 실제 코드 실행·타이밍 범위·coverage·null·본문 단어 대응 | 강제 정렬만으로 음성 원문 완전성 |
| 모의 브라우저 | 재시도·부분 ZIP·실제 인코더·복사·하이라이트·trim·오프라인 | 실제 Canvas 인증/생성·실기기 잠금 |
| 실제 기기/청취 | 인물 구별·연기·문단 컷·잠금·회전·전체화면 | 다른 모든 기기의 동작 |
| 공개 배포 검사 | 최종 커밋·HTTP·SHA·catalog·MP3·manifest·페이지 기능 | 사용자 다운로드 OS 저장 완료 |

```powershell
# 스킬 저장소의 실제 공통 모듈 회귀검사
python scripts/verify_paragraph_cuts.py
python scripts/verify_karaoke.py --browser-path "C:/Program Files/Google/Chrome/Application/chrome.exe"
python scripts/verify_fullscreen.py --browser-path "C:/Program Files/Google/Chrome/Application/chrome.exe"
python scripts/verify_reader_features.py --browser-path "C:/Program Files/Google/Chrome/Application/chrome.exe"
python scripts/verify_drama_workflow.py --browser-path "C:/Program Files/Google/Chrome/Application/chrome.exe"
# 전개된 프로젝트의 전체 재현: 모델 준비 필요, 인공 톤 사용
python production/smoke_template.py
```

브라우저 검증 스크립트의 인자는 `--help`로 확인한다. 현재 회귀 스크립트 중에는 환경의 브라우저 경로가 고정된 것이 있으므로 실행 전에 수정한다. 수정한 테스트도 소스와 함께 보관한다. `--skip-whisper`는 진단용이며 전체 재현 성공 판정이 아니다. 인공 사인파를 사용한 Whisper 실행은 배선·fallback 검사로 표시하고 실제 발화 인식 품질로 계산하지 않는다.

이 웹사이트 제작 시 새로 수행한 결과는 `verification.json`에 기록한다. 과거 verification/ 보고서는 당시 코드·환경의 결과이며 이번 실행으로 자동 승격하지 않는다. 사람 청취·실제 Canvas 생성·실기기 시험은 별도 true/false 필드로 보고한다.

## 22. GitHub Pages 공개 배포와 배포본 재검증

먼저 실제 사이트 저장소 경로와 remote URL을 확인한다. sparse checkout이면 명시적 경로를 `--sparse`로 stage한다. 입력 ZIP·원본 MP3·모델·임시 WAV·개인 경로·API 키를 공개에 넣지 않는다. 공개가 승인된 콘텐츠 범위만 올린다.

```powershell
# 증분 경로: release 저장소에서 실행. 장 번호와 staging 경로를 맞춘다.
git status --short
git remote -v
git add --sparse --pathspec-from-file=C:/work/import-ch30/production/audiobook/stage-ch30.txt
git diff --cached --stat
git diff --cached -- volume-3/audio/catalog.json volume-3/offline-manifest.json
git commit -m "Add reviewed chapter audio, timing and offline resources"
git push origin main
gh api repos/OWNER/REPOSITORY/pages/builds/latest
```

GitHub Pages가 branch source를 사용하면 저장소 루트 또는 `/docs`를 설정한다. 정적 파일에는 `.nojekyll`을 두어 파일 처리 차이를 줄인다. 저장소 이름이 URL 경로에 포함되므로 `/audio/...` 같은 origin 절대 경로를 피하고 `audio/...` 상대 경로를 쓴다. 새 배포가 보일 때까지 HTTP 응답과 Pages build commit을 확인한다. 임의 대기 시간 후 완료라고 보고하지 않는다.

배포본 검사: index/title/장 목록, catalog 신규·기존 장, timing 모든 src, MP3 응답 크기와 로컬 SHA, offline-manifest 해시, 코드 복사 HTML 바이트, 모바일·태블릿 가로·세로·글꼴 확대·실제 재생 첫/중간/끝·단어 추적. 서비스워커 기존 캐시가 새 코드를 가리는지 새 브라우저 context와 기존 저장 상태 모두 확인한다.

전체 다운로드 묶음이나 문서 페이지도 소스와 함께 하나의 커밋에 넣는다. HTML·manifest만 먼저 배포하고 아직 없는 MP3를 참조하지 않는다. 오류 시 이전 검증 커밋을 복원하고 배포를 재검증한다. reader의 한 장만 되돌릴 때 다른 장 catalog를 덮어쓰지 않는다.

## 23. 문제별 진단표

| 증상 | 먼저 확인 | 처리 |
| --- | --- | --- |
| 복사했는데 파일 경로만 붙음 | 클립보드 실제 문자열·선택 대상 | HTML 본문 fetch + 상태/해시 검증 후 복사 |
| 281KB인데 25MB가 복사됨 | manifest 항목·합본 선택·다른 장 | 장별 HTML 한 파일만 선택·바이트 대조 |
| 한글이 ? 또는 엔티티로 보임 | 원본 UTF-8·셸 인코딩·double escape | 원문 파일에서 재생성하고 바이트 검사 |
| Canvas 음성 데이터 없음 | 실행 호스트·모델·inlineData·빈 후보 | 성공으로 저장하지 않고 제한 재시도·원인 보고 |
| 버튼이 계속 안 눌림 | blocking alert·finally·disabled | 행 상태 오류를 비차단 UI로 표시하고 busy 상태 해제 |
| 미확정 화자로 생성 차단 | sentence review·문맥·관계 | 근거를 검토해 대본 수정 후 전체 재생성·회귀검사 |
| ZIP에 몇 문장 없음 | complete/missing·PARTIAL | 실패 구간 생성·원문 지문 대조 후 다시 ZIP |
| 추가 장이 메뉴에 안 나옴 | catalog·장→권·HTTP404 | 기존 catalog 보존하며 신규 장 추가 |
| 다른 문장이 강조됨 | 반복 문장·tokenization·old timing | 순서/ID/해시를 대조해 장 정렬 재생성 |
| 단어가 아래 가려짐 | 실제 재생바 rect·active word·follow | 공통 가시영역 helper를 매 tick 적용 |
| 문단 연결이 끊김 | 실제 문단 ID·trim·플레이어 모드 | Web Audio 예약과 boundary 기준 확인 |
| 첫/마지막 자음이 잘림 | silence threshold·안전 여유 | 보수적 bounds 복원, 실제 청취로 재확인 |
| 화자 음량이 들쭉날쭉 | baseline·새 화자 gain·0 기본값 | 고정 화자 보정·이전 gain 보존 |
| 오프라인에 옛 MP3가 나옴 | URL 재사용·saved cache | 내용 해시 파일명과 새 manifest 사용 |
| 가로에서 장 선택 테스트 실패 | 상단 접힘 메뉴 | 설정을 펼친 후 선택; 숨은 select를 사용자 조작으로 주장하지 않음 |
| 화면 꺼지면 멈춤 | HTMLAudio 호환·OS 정책 | Media Session·호환 모드·실기기 검사, 영구 재생 보장 금지 |
| file://에서 그림/PDF/오디오 오류 | CORS·canvas taint·fetch | localhost/HTTPS 동일 origin에서 시험 |

## 24. AI 인수인계 산출물과 종료 조건

내부 작업에는 원문 범위표·page order·TTS 입력·배역표·문장별 검토·생성 HTML·SCRIPT·INDEX JSON/CSV·받은 ZIP SHA·원본 보관 위치·음량 기준·gain·정렬 캐시 지문·coverage·본문 매핑·배포 파일 목록·최종 commit·검증 보고서를 남긴다.

공개 매뉴얼에는 실제 알고리즘과 템플릿·스키마·창작 샘플·명령·검증 방법을 제공하되 사용자 원문·다운로드 경로·인증 자료를 넣지 않는다. AI가 URL만 전달받아도 `llms.txt` → `ai-manifest.json` → `manual.md` → 필요한 소스 파일로 이동할 수 있어야 한다. JavaScript 실행 없이 원문 Markdown과 JSON을 읽을 수 있어야 한다.

작업 완료 보고는 새로 처리한 장, 개별 MP3 수, 누락/미매핑, 단어 타이밍 coverage, 공개 URL, 최종 commit, 자동 검사 결과, 실제 생성·청취·기기 시험의 실시 여부를 포함한다. 전체 소설·전체 기기·완벽한 연기처럼 검사 범위를 넘어서는 표현을 쓰지 않는다.

## 25. 공식 참고 문서와 변경 주의

제작 소스는 이 패키지의 고정 버전이 기준이다. 외부 문서는 API 의미와 변경 확인용이며 서로 다른 모델 세대의 태그·인증 방식·SDK를 이 템플릿에 자동 이식하지 않는다.

- [Google TTS 공식 문서](https://ai.google.dev/gemini-api/docs/speech-generation): 음성 모델·제어 방식 확인. 공식 API 설명은 Canvas 무키 실행을 보장하지 않는다.
- [faster-whisper 원본 저장소](https://github.com/SYSTRAN/faster-whisper): 설치·모델·word timestamps와 버전 확인.
- [Media Session API](https://developer.mozilla.org/en-US/docs/Web/API/Media_Session_API): OS 미디어 제어 연결.
- [Screen Wake Lock API](https://developer.mozilla.org/en-US/docs/Web/API/Screen_Wake_Lock_API): 화면 유지 요청의 범위.
- [Fullscreen API](https://developer.mozilla.org/en-US/docs/Web/API/Fullscreen_API): 실제 전체화면 진입·종료·권한.
- [GitHub Pages 배포 source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site): branch·폴더 설정.

## 26. 상세 부록 읽기 순서

`START_HERE.md` → `AUDIOBOOK_READER_TEMPLATE_KO.md` → `TTS_CODE_COPY_SITE.md` → TTS 입력/연기/모델/운영/검증 reference → `WHISPER_KARAOKE.md` → `PARAGRAPH_JUMP_CUTS.md` → `LANDSCAPE_INTEGRATION.md` → `READER_RESOURCES.md` → `READER_FEATURE_PARITY.md` 순서로 읽는다. 웹사이트의 자료실에는 이 파일들의 전문과 현재 소스를 모두 제공한다. 부록의 과거 장 제한·예제와 이번 매뉴얼의 최신 문장 규약이 다르면 이번 매뉴얼 및 실제 검증된 소스의 제한을 우선하고 차이를 기록한다.

## 27. 말투·억양·감정선의 실제 청취 검수

세부 계약은 [드라마 대본과 고정 말투 프로필](DRAMATIC_SCRIPT_REVIEW.md)을 따른다. 화자마다 평온한 나레이션, 질문, 긴장, 작은 말, 감정 전환과 독백이 있는 대표 발화를 골라 먼저 생성한다. 원문에 없는 감정을 만들려고 표본을 각색하지 않는다. 승인한 기준 음성의 모델·voice·프로필 지문·본문·파일 해시를 내부 제작 기록에 저장한다.

검수자는 언어와 의도한 억양, 말끝·기본 속도·강세, 인물 정체성, 문맥이 이어지는지, 지시문·화자명이 읽히지 않았는지, 불필요한 웃음·한숨·기침이 없는지 듣는다. 문단 안의 앞뒤 음성도 함께 들어 연결을 확인한다. 청취한 파일과 결과·판단 근거를 기록한다. 이후 장은 기준 음성과 비교하며 문제가 있는 문장만 다시 생성한다.

자동 검사는 프로필·문맥·cue가 요청에 전달됐는지, 원문·고정 배역과 검수 지문이 유지됐는지 확인한다. 실제로 억양이 바뀌지 않았는지, 감정선이 자연스러운지는 청취 항목이다. Whisper의 단어 정렬과 텍스트 해시가 통과해도 이 항목이 자동 통과하지 않는다. 같은 voice명과 프롬프트만으로 모든 생성이 같은 소리가 난다고 보장하지 않는다.

## 28. 원문·삽화·전체장·인쇄 제작 리소스

[전체 제작 리소스](COMPLETE_PRODUCTION_RESOURCES.md)에서 앞서 원칙만 설명했던 추가 영역의 실제 소스·입력 양식·예제를 제공한다. PDF 쪽수 정렬/OCR·교정, 캐릭터 시트 승인, 4×4 장면표·분리·순차 반영, 전체 장·권·부록 읽기 생성, 한 HTML의 전 장 순차 TTS, 다중 문맥 어휘, 연결 인쇄/PDF, Canvas 입력량·시간 실험을 각각 전문 문서로 연결한다.

기본 읽기 생성기는 호환 프로필을 유지한다. 임의 장·권은 새 `scripts/production_kit.py reader`를 사용한다. 장별 TTS HTML에 추가하는 전체장 실행기는 `tts/scripts/build_all_chapters.py`이며 모든 검토 대본을 HTML 내부에 포함한다. 사용자가 받은 ZIP의 오디오 처리는 기존 증분 경로 B를 따른다. 모델 생성·사람 검수·시각적 OCR 교정·실기기 동작은 소스 파일이 포함됐다는 이유만으로 완료가 되지 않는다.
