---
name: gemini-canvas-tts
description: 원문이나 각색 원고를 Gemini Canvas용 장별 드라마 TTS HTML로 제작한다. 고정 성우·페르소나, 감정과 독백 효과, WAV 다운로드·검증·재시도·MP3 합치기와 파일명 색인이 필요한 경우 사용한다.
---

# Gemini Canvas 드라마 TTS

신규 오디오북은 `production_contract: dramatic-tts-2` 입력과 `assets/dramatic-example.json`을 사용한다. 배역별 speech_profile과 실제 앞뒤 문맥·원문 cue를 검토하고 `scripts/review_script.py prepare`로 검수용 HTML/MD를 먼저 만든다. 검토자가 `approve`로 근거를 기록한 REVIEW_RECEIPT를 `build.py --review`에 전달한다. 검수 후 입력을 바꾸면 다시 검수한다. 이 스킬이 포함된 audiobook-reader 패키지의 `references/DRAMATIC_SCRIPT_REVIEW.md`에 전체 실행법이 있다. 아래 과거 TXT·예제 경로를 신규 검수 완료 결과로 취급하지 않는다.

텍스트를 장별로 낭독하는 HTML과 음성 파일 색인을 만든다. Python 3 표준 라이브러리와 검증용 Node.js를 사용한다. 원문 HTML의 모든 글을 무작정 낭독하지 말고 사용자가 지정한 본문 층을 추출한다.

## 기본 결정

- 기존 각색본을 요청했다면 각색본만 포함하고 원문·대응 번역·메뉴·접기 설명·화자 라벨은 제외한다. 원문 낭독 요청이면 원문을 그대로 사용한다. 별도 요청 없이 요약·번역·웹소설 재각색을 하지 않는다.
- 사용자에게 주어진 장 구분과 작품명·출력 경로를 따른다. 텍스트만 있다면 우선 `.txt` 입력 모드로 누락 없는 나레이션 버전을 만들 수 있다. 대사·독백이 있는 작품은 문맥으로 화자를 확정해 JSON 모드로 작성한다.
- 기존 고정 성우표가 있으면 이어 쓰고, 없으면 배역별 voice와 persona를 먼저 지정해 입력 JSON에 고정한다. 익명 인물은 장면별로 구분한다. 비슷한 이름을 한 인물로 임의 병합하지 않는다. 목소리 누락은 실패로 처리한다.
- 기본 모델은 요청 이력을 보존한 `gemini-2.5-flash-preview-tts`다. 모델의 설명·음성 목록은 [공식 모델·음성 안내](references/model-and-voices.md)를 먼저 읽는다. 모델명은 입력 JSON으로 바꿀 수 있지만 실행은 언제나 키를 입력하지 않는 Gemini Canvas HTML 경로로만 한다. API 키·REST·SDK·CLI·서버 프록시로 우회하지 않는다. 모델이 Canvas 호스트에서 지원되지 않으면 실패 원인을 기록하고 멈춘다.
- HTML은 API 키 입력란과 자격 증명을 포함하지 않는다. `const apiKey = ""`는 인증이 아니며, 이 스킬이 키를 요청하거나 생성·저장·공개하지 않는다. 일반 로컬/Pages 실행만으로 음성 생성이 보장되지 않는다. 실행 시험 없이 Canvas 다운로드·음성 품질을 완료했다고 말하지 않는다.

## 제작 순서

1. [제작·연기·추출 절차](references/workflow.md)를 읽고 낭독 대상, 장, 장면, 화자, 본문을 정리한다.
2. [입력 스키마와 파일명](references/input-and-index.md)에 따라 book JSON을 만든다. 재현 가능한 최소 예시는 `assets/example-book.json`이다. 장마다 narration / dialogue / monologue를 구분하고 감정·속도·쉼·비언어 연기를 작성한다.
3. [모델·음성·감정 연기 지침](references/model-and-voices.md)을 읽고 구간마다 지속 감정과 순간 효과를 분리한다. 독백은 가까운 사람에게 나직하게 말하듯 **정상 발성**으로 생성한다. 속삭임·과한 숨소리를 피한다. 생성 음성은 원음으로 요청하고, 독백에만 승인된 짧은 에코·리버브를 후처리한다. 나레이션과 대사는 원음이다. 상세 값은 [오디오·Canvas 운영](references/runtime-and-download.md).
4. `scripts/copy_site.py`의 공통 렌더러와 `assets/canvas-template.html`로 생성한다. `build.py`는 장별 HTML과 함께 `output/code-copy/` 코드 복사 웹사이트도 만든다. 사이트용 생성기를 따로 만들지 않는다. segment.review의 attribution/classification/performance가 confirmed이고 evidence에 실제 검토 근거가 있어야 음성 생성할 수 있다. TXT 입력은 검토 전 초안이며 자동 확정하지 않는다.

```shell
python scripts/build.py assets/example-book.json --out output
python scripts/build.py source.txt --prefix MYBOOK --title "작품명" --out output
```

5. `node scripts/verify.cjs output`으로 JS 문법, 임베디드 대본/JSON 일치, 파일명 중복과 본문 SHA, 배역·효과 경로, 독백 DSP를 검증한다. `python scripts/self_test.py`는 다른 입력의 보존 및 누락 배역 거부를 시험한다.
6. `python scripts/verify_copy_site.py output/code-copy`로 실제 브라우저 복사와 공통 렌더러 일치를 확인한다(Playwright 필요). 사용자에게 `code-copy/` 웹사이트, HTML, 대본 JSON, 색인 JSON/CSV를 전달한다. 사이트에서 장 선택 → 코드 복사 → Gemini Canvas에 붙여 넣기 → **전체 생성 후 MP3 ZIP 다운로드** 순서로 사용한다. `code-copy/` 전체를 지정 경로에 배포하며 manifest의 크기·SHA-256을 공개 파일과 재대조한다. 실패하면 [다운로드 진단](references/runtime-and-download.md)을 따른다. 실제 생성·청취 시험 여부는 따로 보고한다.
7. 사용자가 받은 파일을 정리하라고 하면 색인과 `.verified.json`으로 장·장면·화자·본문 지문을 맞춘다. `(1)` 파일, 다른 장·버전, 누락·중복을 구분하고 검증되지 않은 파일을 임의 교체하지 않는다. 공개 배포는 요청된 저장소·범위에서만 수행한다.

## 포함 자산

- `assets/canvas-template.html`: 기존 파우스트 V04 제작기에서 작품 정보를 분리한 실제 HTML. 개별 생성, 일괄 처리, 수동 저장, 폴더/선택 파일 검사, 재시도 보고서, MP3 합치기 포함.
- `assets/demo/*.html`: 예제 원고로 이미 생성된 실행용 HTML. 템플릿 토큰이 없는 파일을 Canvas에 사용한다.
- `scripts/build.py`: 다른 작품용 HTML 및 색인을 만드는 재사용 생성기.
- `scripts/verify.cjs`, `scripts/self_test.py`: 자동 검증. 실제 모델 생성·사람의 청취·Canvas 호스트 기능을 대신하지 않는다.
- `references/provenance.md`: 제작 계기, 원본 파일, 공식 문서와 제약.


## 문장별 음성 제작 필수 규칙

한 문장 = 한 생성 요청 = 한 개별 WAV/MP3다. 문단 전체나 배우가 이어 읽을 여러 문장을 한 요청으로 묶지 않는다. 배포 ZIP은 개별 문장 MP3를 유지한다. 합본은 선택적 청취 파생물이며 문장 파일을 대체하지 않는다.

각 segment는 sentence_id, paragraph_id, context_before/context_after(문장 ID 배열), 문장별 performance.sentence_persona, performance.design을 가진다. 기본 배역 페르소나는 유지하되 해당 문장의 상대·목적·현재 감정을 별도로 적용한다. 같은 문단의 분위기·호흡을 이어 주며 분리 생성한다.

앞뒤의 ‘울부짖었다·웃었다·울었다’ 같은 묘사를 읽고 누구의 어느 발화에 적용되는지 찾는다. performance.cue_links에 source_sentence_id, target_sentence_id, cue_text, instruction을 기록한다. 해당 단서가 없으면 빈 배열로 명시한다. 단서가 다른 인물/시점이면 억지로 적용하지 않는다. 웃음·울음의 강도·위치는 근거에 맞추며 기계적으로 덧붙이지 않는다.

검토는 speaker_pass, cue_pass, continuity_pass의 세 항목으로 각각 기록한다. review.evidence와 review.sentence_boundary_evidence에는 실제 문맥·분할 근거를 적는다. 생성기나 정규식이 검토를 confirmed로 자동 변경해서는 안 된다. 화자가 애매하면 review.attribution=user_review_required로 두고 질문 대상 문장·앞뒤 문맥·후보·판단 근거를 사용자에게 제시한다. 승인 전 그 문장은 생성 차단한다. 나레이터로 임의 대체하지 않는다.

문장 분할 시 인용부호·약어·소수·말줄임표·감탄사에 주의한다. 문장 경계의 자동 탐지는 보조 검사일 뿐 의미 검토가 아니다. 기존 문단의 문자 범위와 문장 순서를 유지하며 누락·중복을 대조한다. 이전 문단형 대본은 신규 문장 검토 전까지 생성 불가 초안이다.
