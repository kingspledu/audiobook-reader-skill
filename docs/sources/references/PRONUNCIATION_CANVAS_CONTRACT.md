# 워크북·My Weird School 발음 제작 필수 규격

워크북과 My Weird School 발음 작업에는 이 규격을 반드시 적용한다. 기준은 [기계 판독 규격](../assets/pronunciation-canvas/profile.json)과 아래의 실제 Canvas HTML이다. 성우, 제작 단위, ZIP 형식, 순차 진행 구조를 바꾸려면 프로젝트 소유자의 명시적 변경 지시가 필요하다.

## 기준 HTML

- [전체 실행 HTML · 560개](../assets/pronunciation-canvas/workbook-vol1-canvas.html). 새 작업은 이 파일과 같은 전체 유닛 실행 구조로 만든다.
- [이어 만들기 HTML · 540개](../assets/pronunciation-canvas/workbook-vol1-canvas-from-u2.html). 이미 받은 C01을 보관하고 C02부터 C28까지 실행하는 예다.
- [영어·파일명·본문 해시 색인](../assets/pronunciation-canvas/mp3-index.json). 한글 뜻과 교재 번호는 학습 페이지의 기존 데이터를 따른다.

## 제작과 재시작

1. 영어 원문과 교재 번호를 고정한다. 워크북은 TEST와 U 번호, My Weird School은 책·챕터·TEST·항목 번호를 그대로 사용한다. 워크북은 유닛마다 20개, My Weird School은 기존 TEST 4개가 있는 챕터별 학습 세트마다 20개다.
2. 미국식 영어 학습용 목소리를 **Gacrux** 한 명으로 고정한다. 각 표현 또는 완성 문장 그대로 한 번씩 읽고 MP3 하나로 저장한다. 번호, 한글 뜻, 지시문, 효과음은 음원에 들어가지 않는다.
3. **한 개의 자체 포함 Gemini Canvas 실행 HTML**에는 최대 1,000개 표현을 넣는다. 시작 버튼 하나로 유닛 순서대로 실행한다. 코드 복사 안내 화면도 필요하다면 실제 실행 HTML과 별도 파일로 제공한다. 유닛별 ZIP 제작 흐름을 전체 ZIP 하나로 대체하지 않는다.
4. 같은 탭에서 유닛을 순차 처리하고, 완성된 유닛마다 MP3 20개와 JSON·CSV 색인이 든 ZIP을 요청한다. 완료한 ZIP의 다시 받기 링크를 유지한다. 실패한 유닛에서 멈추고 같은 탭에서는 성공한 항목을 재사용한다. 새 탭에서 재개할 때는 이미 검증한 ZIP을 보관하고 누락된 유닛부터 이어 만들기를 사용한다.

## 필수 검사와 공개 배포

- [My Weird School 제작·검증·재현 자료](MY_WEIRD_SCHOOL_PRONUNCIATION_RELEASE.md)를 참고한다. 이 배포의 C25에만 승인된 예외가 있다. 정확히 두 위치를 기존 TTS로 두고, 검증을 통과한 MP3 18개를 적용한다.
- 문서 게시 전 [검사기](../scripts/verify_pronunciation_canvas.py)로 기준 HTML에 내장된 유닛 순서, 원문 해시, 파일명, Gacrux 설정, 유닛당 20개, HTML당 최대 1,000개 및 참조 실행 구조를 검사한다. 제작 매뉴얼 빌드도 이 검사를 통과해야 한다.
- MP3 배포 전 `mp3-zip-index-1`의 완성 여부, 누락 목록, 유닛 번호, 항목 순서, 본문과 해시, 성우, JSON·CSV 및 MP3 파일 목록과 ZIP CRC를 대조한다. 실제 MP3를 디코딩해 비어 있거나 무음에 가까운 파일을 걸러 낸다. 불완전하거나 일치하지 않는 유닛은 공개 페이지에 추가하지 않는다.
- 순차 제작 중에는 **검증이 끝난 유닛만 먼저 공개**할 수 있다. 기존 워크북 번호 버튼 또는 My Weird School의 한글 뜻 버튼을 해당 MP3에 연결한다. 배포 뒤 공개 파일의 바이트와 버튼 연결을 대조한다. 다운로드 요청, 실제 디스크 저장, 브라우저 재생, 사람의 발음 청취는 각각 확인한다.
