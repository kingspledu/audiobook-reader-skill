# 전체 제작 리소스: 원문에서 삽화·TTS·읽기·인쇄까지

2026-12-06 보완판. 앞선 매뉴얼에서 원칙만 설명했던 여덟 영역에 문서·도구·입력 양식·창작 예제·검증 경로를 추가했다. 책별 원문·실제 삽화·캐릭터 시트·음성은 사용자가 준비하는 별도 프로젝트 자산이다. 이 패키지는 특정 소설이나 개인 다운로드 폴더를 공개하지 않는다.

## 빠른 경로

| 제작 영역 | 상세 지침 | 실제 도구와 입력 |
| --- | --- | --- |
| 4×4 삽화와 순차 반영 | [삽화 제작](ILLUSTRATION_4X4.md) | production_kit.py art, scene-plan.json, character-bible.template.json |
| 인물 외형 승인·변경 | [캐릭터 기준](CHARACTER_CONTINUITY.md) | 캐릭터 시트 양식, 원문 근거와 승인 이미지 SHA |
| 스캔·OCR·완결 본문 | [PDF 원문 복원](SCAN_SOURCE_RECONSTRUCTION.md) | production_kit.py scan, assemble_reviewed_source.py |
| 전체 장·권·부록 읽기 | [확장 읽기 생성](EXTENDED_READER.md) | production_kit.py reader, book.json |
| 한 HTML의 전 장 TTS | [전체장 순차 실행](ALL_CHAPTER_CANVAS.md) | tts/scripts/build_all_chapters.py |
| 문맥 어휘·누락 검사 | [어휘 검수](CONTEXT_VOCABULARY.md) | production_kit.py vocab, 문장별 term/start/meaning |
| 연결 인쇄·PDF | [인쇄 생성](PRINT_READER_PDF.md) | production_kit.py print, export_print_pdf.py |
| Canvas 입력량·시간 | [용량 실험](CANVAS_CAPACITY_TEST.md) | assets/production-kit/canvas-capacity.html |

이 문서의 `scripts/`는 **공개 스킬 저장소 루트**의 경로다. `tts/scripts/`는 init_workspace가 만든 프로젝트 경로다. 스킬 루트의 TTS 생성기 경로는 `assets/gemini-canvas-tts/scripts/`이다. 혼동하지 않는다.

## 설치와 창작 예제 재현

```powershell
git clone https://github.com/kingspledu/audiobook-reader-skill.git
Set-Location audiobook-reader-skill
python -m pip install -r assets/production-kit/requirements.txt
python scripts/production_kit.py --help
python scripts/production_kit.py reader --book assets/production-kit/example/book.json --out C:/work/kit-reader
python scripts/production_kit.py vocab --book assets/production-kit/example/book.json --out C:/work/vocabulary-report.json
python scripts/production_kit.py art --book assets/production-kit/example/book.json --plan assets/production-kit/example/scene-plan.json --grid assets/production-kit/example/synthetic-grid.png --out C:/work/art-batch
python scripts/production_kit.py scan --pdf assets/production-kit/example/synthetic-scan.pdf --order assets/production-kit/example/page-order.json --out C:/work/extracted-pages
python scripts/production_kit.py print --book assets/production-kit/example/book.json --out C:/work/print-reader
python scripts/export_print_pdf.py --html C:/work/print-reader/index.html --out C:/work/reader.pdf --browser-path "C:/Program Files/Google/Chrome/Application/chrome.exe"
```

모든 생성 대상은 새 폴더다. 이미 결과가 있으면 다른 폴더를 사용한다. 출력 경로의 존재만 보고 완료로 판정하지 않는다. 오류가 나면 로그를 확인하고 원본 입력을 보존한다. 테스트의 합성 이미지와 PDF는 배선 확인용이며 모델이 생성한 삽화·스캔 OCR 정확도·사람의 시각 승인을 대신하지 않는다.

검증 환경의 직접 의존성은 `assets/production-kit/requirements-tested.txt`, Python/Node/OS 정보는 `environment.json`에 기록했다. 같은 환경을 재현할 때 범위형 requirements 대신 해당 고정 버전을 사용한다. OS 바이너리·브라우저·모델·모든 전이 의존성을 동결한 컨테이너는 아니며, 실제 OCR은 별도 Tesseract 실행 파일과 언어 데이터가 필요하다. 이 패키지에 OCR 실행 파일이나 모델이 포함돼 있다고 추정하지 않는다.

## 단계 연결

PDF 페이지 목록을 검토하고 본문을 교정한다. 확정 문단·문장 ID를 가진 확장 book JSON을 만든다. 캐릭터 근거와 승인 시트를 준비한다. 기본 읽기 페이지를 먼저 생성해 본문을 검수한다. 장면표의 문장·문단에 승인된 4×4 셀을 연결해 재생성한다. 어휘 뜻과 누락 구간을 검토한다. 별도 TTS JSON은 같은 문장 ID와 원문으로 만들고 드라마 검수→장별 HTML→선택적 전체장 HTML 순서로 생성한다. 사용자가 받은 MP3 ZIP은 기존 증분 오디오 경로로 처리한다.

새 읽기 생성기는 임의의 양의 정수 장·권과 명시된 부록을 지원한다. 오디오 분석용 기존 도구는 영어와 두 자리 장(1~99) 계약을 유지한다. 모든 생성기가 아무 언어·권수의 전체 오디오를 자동 처리한다고 주장하지 않는다. 새 권의 신규 catalog와 오프라인 manifest는 확장 읽기 생성기가 만들고, 추가 음원은 명시적인 장→권으로 증분 연결한다.

## 공개 검증과 인수인계

각 배치의 원본·입력 지문·승인 근거·셀 파일 SHA·본문 앵커·배포 경로·commit·공개 응답 해시를 기록한다. 장면이 생성될 때마다 해당 16셀과 연결된 본문·manifest를 같은 커밋에 반영한다. 다음 배치를 배포하기 전 직전 Pages commit 성공을 확인한다. 모델 생성 대기 중 다음 배치의 원문 검토는 진행해도 된다.

검증 항목: 창작 33문장 보존, 30·46장과 부록 47의 두 권 생성, 문장 안 다중 어휘, 16셀 좌표·파일, 뒤바뀐 PDF 쪽 순서, 인쇄 이미지 로드·PDF 렌더, 전체장 순차 ZIP, 용량 실험 시간/JSON/CSV, 모바일 화면, 다운로드·소스 묶음 SHA. 실제 모델 삽화 생성·실제 스캔 OCR 엔진·Canvas 무키 호스트·음성 청취·물리 기기 잠금은 별도 실행 여부를 보고한다.

## 기존 지침과의 관계

기본 `build_reading_html.py`와 `run_pipeline.py`의 1~29장/3권 프로필은 호환 경로로 남긴다. 새 확장 경로는 `scripts/production_kit.py reader`이며 기존 사이트를 덮어쓰지 않는다. `TTS_CODE_COPY_SITE.md`의 신규 생성 예제는 사전 검수와 `--review`가 필요하다. 이전 문장 계약의 이관·검증은 신규 드라마 검수를 통과한 것과 구분한다. 인쇄 이미지 폭이나 배치 빈도는 현재 프로젝트 설정으로 기록하고 과거 요청의 모든 수치를 동시에 강제하지 않는다.
