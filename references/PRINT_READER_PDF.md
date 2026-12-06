# 본문·어휘 연결 인쇄와 PDF 내보내기

초기 읽기 워크시트와 오디오북 웹 리더는 다른 출력이다. 이 보완 도구는 같은 확정 book JSON에서 인쇄 전용 HTML을 만든다. 본문이 페이지 1에서 끝나도 페이지 2로 계속 흐르며 임의의 파트 경계로 끊지 않는다. 문장과 그 어휘를 같은 행으로 묶고 행 내부 페이지 분할을 피한다.

```powershell
python scripts/production_kit.py print --book book.json --out C:/work/print-reader
python scripts/export_print_pdf.py --html C:/work/print-reader/index.html --out C:/work/reader.pdf --browser-path "C:/Program Files/Google/Chrome/Application/chrome.exe"
```

기본 B5, 14mm 여백, 본문/어휘 약 2:1 열, 단어 칸 상단 정렬이다. 이미지가 있으면 정상 본문 열 폭의 2/3(전체 가용 폭의 약 44.4%)·좌우 교대 float를 사용하고 높이는 65mm 이내로 둔다. 전체 페이지의 2/3를 그림에 주어 본문이 한두 단어 폭으로 좁아지지 않게 한다. 그림·해당 문단의 페이지 분할을 피하되 지나치게 긴 문단은 별도 검수한다. 프로젝트에서 최종 폭/크기/간격을 다르게 확정하면 print CSS를 변경하고 다시 검수한다. 과거의 1/3·1.7배·전체 폭 요구를 동시에 적용하지 않는다. 이 결과를 과거 워크시트 디자인의 픽셀 단위 복제라고 보고하지 않는다.

본문 원문과 어휘는 동일 sentence-row 안에 있으므로 관련 문장이 다음 페이지로 이동하면 어휘도 이동한다. 한 행이 종이의 가용 높이보다 큰 경우는 CSS만으로 보장할 수 없다. 긴 문장·많은 어휘의 행은 검수 후 명시적인 분할 규칙을 정한다. 테스트가 작은 문장을 사용했다면 긴 문장 인쇄까지 검증됐다고 주장하지 않는다.

## 이미지·한글·빈 페이지 오류

export 도구는 로컬 HTTP 서버로 HTML을 열고 모든 이미지 naturalWidth와 font 준비를 기다린 후 Chromium의 print PDF를 호출한다. canvas.toDataURL을 사용하지 않으므로 tainted canvas 오류 경로를 피한다. remote 이미지나 읽을 수 없는 file URI를 섞지 않는다. 이미지는 승인한 로컬 사본으로 출력 폴더에 포함한다. 누락 이미지를 감추고 성공으로 표시하지 않는다.

한국어·CJK 글꼴이 실제로 설치돼 있는지 확인한다. PDF에서 글자가 추출된다고 시각적으로도 맞는 것은 아니다. 도구는 PDF 각 페이지를 PNG로 렌더해 옆 폴더에 남긴다. 모든 페이지를 보고 잘린 글자·단어 칸·그림 해상도·빈 페이지·이상한 줄바꿈을 확인한다. PDF 추출 텍스트로 본문 누락·중복도 함께 대조한다.

브라우저 ‘인쇄/PDF 저장’ 버튼은 수동 경로다. 자동 export는 로컬 Chromium과 Playwright가 필요하다. 일반 PDF와 flattened/raster PDF는 다른 산출물이며 이 도구는 기본적으로 텍스트가 남는 일반 PDF를 만든다. raster flatten이 요청되면 페이지 PNG를 별도 PDF로 묶고 텍스트 선택·접근성 손실을 설명한 뒤 검수한다.

일반 PDF와 함께 별도 raster PDF를 만들려면 `--flatten-out C:/work/reader-flattened.pdf --raster-dpi 150`을 추가한다. 원본 일반 PDF는 유지한다. 각 페이지를 지정 DPI로 렌더해 이미지 PDF로 만들기 때문에 파일 크기가 커지고 검색/선택 가능한 텍스트와 접근성 정보가 사라진다. 두 파일을 각각 열어 페이지 수와 시각적 내용이 같은지 확인한다. 공개 예제는 이 경로로 생성한 창작 자료다.
