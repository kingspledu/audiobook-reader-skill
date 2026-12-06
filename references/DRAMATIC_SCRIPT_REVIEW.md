# 드라마 대본 선행 검수와 고정 말투·억양

신규 제작 계약: `dramatic-tts-2`. 원문과 문장 ID를 확정하고, 고정 배역표와 문장별 연기를 검토한 뒤 Canvas HTML을 만든다. 기존 문장별 분리 생성·개별 MP3·문단 컷·원문 보존은 유지한다.

## 입력과 산출물

입력은 검토자가 편집한 TTS book JSON이다. 책 전체 cast와 chapters/segments를 포함한다. `production_contract: dramatic-tts-2`, `editorial_status: reviewed`, `detailed_performance_required: true`가 필요하다. 사전 대본 작성은 미검토 항목을 표시할 수 있으나, HTML 생성용 검수 기록은 모든 기존 검토 항목을 통과해야 작성된다.

| 파일 | 용도 |
| --- | --- |
| DRAMA_SCRIPT.html | 본문·프로필·연기 지시·원문 근거를 나누어 읽는 검수 페이지 |
| DRAMA_SCRIPT.md | AI와 편집자가 읽는 동일 내용 Markdown |
| REVIEW_MANIFEST.json | 원본 입력 지문, 문장 수, 검수 화면 파일 지문 |
| REVIEW_RECEIPT.json | 검토자·근거·검토 범위·검토한 입력 지문 |
| 장별 Canvas HTML / SCRIPT / INDEX | 검토한 입력으로 생성하는 실행 자료 |

현재 공개 예제는 세 문장으로 직접 작성한 창작 텍스트다. 검수 기록의 이름은 예제 작성자이며 실제 음성 생성·청취를 했다는 뜻이 아니다. 사용자 작품을 같은 근거로 자동 승인하지 않는다.

## 화자 프로필

```json
{
  "name": "Narrator",
  "voice": "Charon",
  "persona": "Restrained first-person observer; normally voiced.",
  "speech_profile": {
    "language": "en-US",
    "accent": "Keep the General American English selected for this example.",
    "intonation": "Measured phrases; finish key words clearly.",
    "pace_baseline": "Conversational, without rushing unstressed words.",
    "pronunciation": [{"text": "example term", "reading": "reviewed pronunciation guidance"}],
    "avoid": ["Unplanned accent switches.", "Whisper, exaggerated breath, invented coughs or laughter."]
  }
}
```

language/accent/intonation/pace_baseline은 비어 있지 않은 문자열이다. pronunciation은 text/reading 객체 배열이며 예외가 없으면 빈 배열로 명시한다. avoid도 문자열 배열로 명시한다. 이 필드는 자연어 연기 조건으로 프롬프트에 들어간다. 기본 2.5 모델의 별도 공식 API 파라미터나 태그로 소개하지 않는다.

사용자 원문과 설정에 맞는 억양을 선택한다. 특정 문화권이나 출신의 말투를 기본 오류로 규정하지 않는다. 감정·상대·목적에 따른 순간적인 억양과 속도 변화는 sentence_persona/design에서 조절하되 인물 정체성·기본 말투를 유지한다. 음성이 기준과 다르면 원문·프로필·지시를 확인하고 해당 문장을 재생성한다.

## 문맥과 행동 묘사 참조

sentence_id는 책 전체에서 유일하다. paragraph_id도 다른 장에서 재사용하지 않는다. context_before/context_after는 실제 존재하는 문장 ID를 원문 순서대로 적고 바로 앞·뒤 이웃을 포함한다. 장 경계도 생략하지 않는다. 검토자가 장면 이해에 필요하다고 판단한 주변 문장을 더 포함할 수 있다.

행동 묘사 cue는 다음 형태다.

```json
{
  "source_sentence_id": "chapter1-p0001-s1",
  "target_sentence_id": "chapter1-p0002-s1",
  "applies_to_cast_id": "narrator",
  "cue_text": "stop by the window",
  "instruction": "Retain the physical stillness; do not invent a sigh."
}
```

cue_text는 source_sentence_id 본문에 실제 있는 부분 문자열이어야 한다. applies_to_cast_id는 발화 대상의 배역 ID다. source 문장의 서술 화자와 행동 주체가 다를 수 있으므로, 자동으로 같은 배역이라고 추정하지 않는다. 자동 검증은 참조 존재·인용 일치·명시된 적용 배역을 검사한다. 대명사나 관계 해석의 사실성은 편집자가 검토한다.

생성기는 원문 registry에서 앞뒤 문장의 text/speaker/kind와 행동 묘사 출처를 해결해 각 장의 SCRIPT와 HTML에 넣는다. 다른 장의 문맥도 그 장 HTML 안에 포함되므로 Canvas에서 외부 파일을 불러올 필요가 없다. makePrompt는 이 정보와 고정 speech_profile을 별도 지시 영역에 전달하며 마지막 낭독 본문에는 현재 발화만 둔다.

## 실제 실행

전개된 PROJECT_ROOT에서 실행한다. 첫 줄 이후 실제 원문·배역·문맥·연기를 편집하고 검토한다.

```powershell
Copy-Item tts/assets/dramatic-example.json tts-book.json
python tts/scripts/review_script.py prepare tts-book.json --out script-review
```

DRAMA_SCRIPT.html을 열어 본문·배역·행동 근거·연기·다음 호흡을 검토한다. 오류는 원본 JSON에서 수정하고 prepare를 다시 실행한다. 아래 reviewer/note에는 실제 검토자와 판단 근거를 넣는다.

```powershell
python tts/scripts/review_script.py approve tts-book.json --out script-review --reviewer "실제 검토자" --note "실제로 확인한 원문·화자·프로필·행동 근거·문장별 연기·연결 판단"
python tts/scripts/build.py tts-book.json --review script-review/REVIEW_RECEIPT.json --out output
node tts/scripts/verify.cjs output
node tts/scripts/verify_site_episodes.cjs output/code-copy
```

prepare는 source를 수정하지 않으며 approve도 미확정을 confirmed로 바꾸지 않는다. approve는 원본과 검수 화면 지문이 맞는지 확인하고 검토자가 진술한 기록을 남긴다. 이 기록은 의미 검토의 진실성을 암호학적으로 인증하거나 사람 청취를 대신하지 않는다. 스크립트가 체크박스를 자동으로 모두 승인하지 않는다.

검수 후 입력이 바뀌면 기존 receipt로 생성할 수 없다. 변경된 입력으로 대본을 다시 만들고 검토한다. Canvas 실행 화면의 대본 편집에서 본문·연기·문맥·억양이 바뀌면 생성이 차단된다. HTML 소스 자체를 수작업 수정해 검수 절차를 우회하지 않는다. 배포 전 최종 HTML을 원본 SCRIPT/INDEX와 다시 대조한다. 한 장의 기준 음성을 만들고 실제 청취한 뒤 전체 생성을 시작한다.

## 기준 음성과 청취 기록

배역별 원문의 대표 발화를 선정하고 모델·voice·프로필 지문·원문·파일 SHA를 내부 기록에 남긴다. 의도한 언어/억양, 말끝·속도, 캐릭터 동일성, 추가 발음·본문 누락, 비언어음의 근거와 위치, 문단 연결을 실제로 듣는다. whisper 강제 정렬과 해시 검사 통과는 이 청취 항목을 자동 통과시키지 않는다.

음량은 화자별 상수 gain으로 보정하고 문장별 강약을 보존한다. 증분 도구의 clip_review_flags는 같은 화자의 중앙값과 큰 차이가 나는 후보이며 그 자체가 실패 판정은 아니다. 모든 보정 MP3는 다시 디코딩해 길이·peak·실제 gain을 검사한다. 전 장 합본이나 무음 삭제는 하지 않는다.

## 호환 자료와 검사

production_contract가 없는 과거 자료는 기존 renderer 계약으로 검사할 수 있다. v2로 자동 승인하거나 문맥·검토 근거를 만들어 붙이지 않는다. 새 책 제작은 v2 예제를 사용한다. 과거 MP3가 정상이어도 프로필 변경 후 재생성한 음원과 동일하다고 간주하지 않는다.

```powershell
python assets/gemini-canvas-tts/scripts/test_drama_contract.py
python scripts/verify_drama_workflow.py --browser-path "C:/Program Files/Google/Chrome/Application/chrome.exe"
```

위 명령은 스킬 저장소에서 실행한다. 실제 renderer·대본 분리·검수 차단·원문 참조·프롬프트·브라우저 UI·코드 복사를 확인한다. 유료 모델 호출은 없으며 실제 Canvas 음성·청취·휴대폰 잠금 재생은 미실시로 기록한다.
