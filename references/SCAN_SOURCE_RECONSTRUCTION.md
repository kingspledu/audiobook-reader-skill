# PDF 스캔에서 완결 본문 복원

인쇄 쪽수와 PDF 물리 페이지 번호를 구분한다. 스캔 도중 좌우 페이지가 바뀌거나 같은 페이지가 중복될 수 있다. OCR 결과의 순서대로 장을 붙이지 않는다. 사용자가 제공한 원본 PDF를 보존하고 SHA를 기록한다.

## 렌더·쪽수 목록

```powershell
python scripts/production_kit.py scan --pdf C:/work/source.pdf --out C:/work/page-inventory
```

모든 물리 페이지 PNG와 CONTACT.png, PAGE_ORDER_DRAFT.json이 생긴다. 원본을 보며 pages 배열을 **의도한 읽기 순서**로 정렬한다. 물리 페이지는 전부 정확히 한 번 나열하고 빈 페이지도 include=false로 명시한다. 인쇄 쪽수, 장 범위, rotate(반시계 도), deskew_degrees, reviewed를 기록하고 최종 approved를 설정한다. 표지·저작권·목차·본문·부록은 서로 구분한다.

## 디지털 텍스트와 실제 OCR

```powershell
python scripts/production_kit.py scan --pdf C:/work/source.pdf --order C:/work/page-order.json --out C:/work/extraction
```

위 명령은 PDF 텍스트 층을 읽는다. 그림뿐인 스캔에는 OCR을 명시한다. 시스템 Tesseract와 선택 언어 데이터, pytesseract가 필요하다. 실제 실행 파일 위치를 지정한다. 데이터가 없으면 오류를 숨기거나 다른 클라우드로 바꾸지 않는다.

```powershell
python scripts/production_kit.py scan --pdf C:/work/source.pdf --order C:/work/page-order.json --ocr --language eng --tesseract "C:/Program Files/Tesseract-OCR/tesseract.exe" --dpi 240 --out C:/work/ocr
```

보정 이미지, raw 텍스트, OCR 단어/confidence/좌표와 EXTRACTION.json을 보존한다. 저신뢰·인용부호·대시·이름·줄끝 하이픈·쪽수·러닝헤더·누락 의심을 원본 확대 이미지와 대조한다. 자동 줄 합치기로 단락·대사를 임의 변경하지 않는다. OCR confidence는 원문의 사실성과 완전성을 보장하지 않는다.

## 교정·장 구분·중간 장 연결

[source-review 양식](../assets/production-kit/source-review.template.json)에 장/권/문단/문장 ID와 정확한 교정 본문, 사용 물리 페이지, 문단별 검토 근거를 작성한다. 페이지 머리글/쪽수 제거와 문자 수정은 correction_evidence에 기록한다. 추출 순서가 바뀌었는지 확인한 후 장을 나눈다. 소설 마지막 장과 Author note/Acknowledgments 같은 부록은 label/kind로 분리한다. 음성 파일 번호가 있다고 소설 장 번호라고 설명하지 않는다.

기존 자료가 한 장 중간에서 끝난 경우 마지막 문단과 새 첫 문단의 실제 문장을 대조한다. joins에 두 인접 paragraph ID와 겹침/누락 없음의 근거를 기록한다. 페이지 경계에서 이어지는 한 문장은 교정 단계에서 원문대로 한 sentence에 넣고 출처 pages를 모두 남긴다. 파일명 숫자만 보고 이어 붙이지 않는다.

```powershell
python scripts/assemble_reviewed_source.py --extraction C:/work/ocr --plan C:/work/source-review.json --out C:/work/reviewed-book.json
```

모든 포함 페이지가 교정 본문에 배정됐는지 검사하고 원본/교정 지문·join·검토 상태를 남긴다. 이 명령은 편집자의 검토를 기록하며 교정문의 정확성을 독립적으로 증명하지 않는다. 전체 글자 대조를 하지 않았다면 full_character_proofread=false로 남긴다. 예제 PDF는 텍스트 층을 가진 합성 문서다. 그 시험 통과를 실제 스캔 OCR 엔진 정확도 시험이라고 보고하지 않는다.
