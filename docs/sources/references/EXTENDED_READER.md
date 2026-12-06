# 30장 이후·임의 권·부록의 읽기 HTML 생성

기존 최소 템플릿의 1~29장/3권 제한을 바꾸지 않고 별도 확장 생성기를 추가했다. 신규 제작에 `scripts/production_kit.py reader`를 사용한다. 기존 운영 읽기 페이지를 덮어쓰는 명령이 아니다. 원문·문단·문장 ID를 확정한 새 JSON으로 빈 출력에 생성한다.

## 입력 규격

[창작 book JSON](../assets/production-kit/example/book.json)은 30장/3권, 46장/4권, 부록 47/4권을 포함한다. chapters[].number는 유일한 양의 정수이며 원문 순서대로 증가한다. volume도 양의 정수로 명시한다. 문단은 id와 sentences 배열을 갖고 각 sentence는 id/text다. 문단·문장 ID는 책 전체에서 유일하다. 원문 공백을 text에 보존한다.

부록에는 `kind: appendix`, `label: Author note`처럼 제목을 명시한다. HTML section ID는 오디오 연결을 위해 chapter-047 형식을 유지하더라도 화면에 소설 47장이라고 표시하지 않는다. 이전 MP3 파일 C47과 부록의 연결은 제작 색인에 별도로 기록한다.

어휘는 sentence_id/id/term/meaning과 선택적 start/sentenceMeaning을 사용한다. 문단 image/alt/scene_id가 있으면 승인 이미지를 figure로 먼저 삽입한다. image 파일은 입력 JSON 폴더 안의 상대 경로다. 외부 URL·프로젝트 밖 경로를 자동으로 가져오지 않는다.

```powershell
python scripts/production_kit.py reader --book book.json --out C:/work/reader-new
python -m http.server 8765 --directory C:/work/reader-new
```

volume-N의 목차·다른 권 링크·어휘·글꼴·테마·독서 위치·PWA 아이콘·공통 가로/전체화면 모듈·플레이어·빈 catalog·권별 offline-manifest를 생성한다. 본문은 초기 HTML에 모두 포함한다. 오디오 없는 장은 읽기가 가능하고 듣기 목록은 비어 있다. 실제 TTS 음성이나 Whisper 시간이 자동으로 생기지 않는다.

PROFILE.json은 권·장·부록·문장 수와 어휘 누락 보고서를 담는다. 기본 오프라인 캐시 이름은 현재 공통 offline.js 계약과 같고 core 이름은 book_id·권별이다. 저장 자료 삭제가 다른 책까지 영향을 주지 않는지 기기에서 확인한다. characters 페이지는 각 권에서 링크되나 별도 페이지 오프라인 저장은 기본 범위 밖이다.

## 오디오 추가

검수한 TTS HTML을 만들고 사용자가 완성한 장별 MP3 ZIP을 받는다. 공개 매뉴얼 경로 B의 `incremental_audio.py prepare --volume N --chapter C`를 사용한다. 이후 레벨 보정·Whisper·publish를 진행한다. 기존 전체 파이프라인을 임의 권 사이트에 그대로 실행하지 않는다. 기존 분석 파일명 glob과 영어 토큰화 때문에 현재 음원 추가는 1~99장·영어 계약이다. 확장 읽기 생성기가 100장 이상 HTML을 만들 수 있다고 오디오까지 지원한다고 말하지 않는다.

검증은 JSON과 HTML의 `(sentence_id,textContent)` 전부, figure 선행, 문단 순서, 어휘 버튼 속 원문 보존, 권별 링크·부록 label·가로모드·큰 글꼴·빈 오디오 상태를 확인한다. 사이트 이름만 바꾸어 복사한 페이지를 새 본문 생성 결과로 간주하지 않는다.
