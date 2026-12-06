# 4×4 삽화: 장면표·참조·검수·셀 분리·배포

이 프로젝트에서 확정한 형식은 4×4/16장면이다. 같은 그리드에 같은 사건을 반복하지 않는다. 원문에서 의미 단위를 먼저 고르고, 삽화를 대응 본문 앞에 삽입한다. 실제 생성 도구는 사용 가능한 이미지 생성 도구를 따르며 이 CLI 자체는 모델을 호출하지 않는다.

## 입력

[창작 장면표](../assets/production-kit/example/scene-plan.json)는 실제 규격 예제다. 각 셀은 id, sentence_id, insert_before_paragraph_id, characters, action, camera, location, continuity, source_quote를 가진다. book JSON의 정확한 문장과 순서를 참조한다. 캐릭터별 승인 reference 파일과 근거도 넣는다.

문장마다 삽화를 기계적으로 늘리지 않는다. 현재 프로젝트의 빈도 목표를 기록하고 sentence_gaps로 과밀/누락을 확인한다. 긴 사건은 3~4문장, 짧은 대화는 더 많은 문장을 묶는 식으로 원문의 장면에 맞춰 판단한다. 동일 인물·사건에서도 전경/중경/얼굴/손/소품/시선/반응숏을 의미가 있는 곳에 배치한다. 시점 변경만으로 새 사건을 꾸미지 않는다.

## 생성 요청 준비

```powershell
python scripts/production_kit.py art --book book.json --plan scene-plan.json --out C:/work/batch-001-prompt
```

PROMPT.txt와 BATCH.json이 생긴다. 실제 이미지 요청에는 프롬프트와 함께 승인된 캐릭터 원본 시트, 앞선 승인 장면, 현재 장소·의상 참고를 첨부한다. SHA 기록이나 텍스트 설명만으로 이미지가 모델에 전달됐다고 가정하지 않는다. 모델이 반환한 정확한 파일 경로를 batch_id와 연결한다. 파일 생성 시간이나 폴더 정렬순으로 추정하지 않는다.

프롬프트는 16셀 동일 격자·row-major·캡션/말풍선/번호 금지·서로 다른 사건·인물 정체성·시점·공간/소품 연속성을 포함한다. 페이지 순서와 인물 관계를 먼저 확인한다. 성인/아동 외형, 가족 관계, 감정과 행동이 원문에 맞는지 본다. 잘못 생성한 이미지가 새 기준이 되지 않도록 폐기 목록과 교정 사유를 남긴다.

## 시각 검수와 분리

전체 그리드와 각 셀을 확대해 얼굴·나이·머리·옷·행동·관계·손·공간·중복 구도·문자 아티팩트·셀 경계를 확인한다. 잘못된 셀은 수정 생성 후 그리드/셀 대응을 다시 기록한다. 불완전한 그림을 승인된 것으로 표시하지 않는다. 계획의 grid_reviewed와 grid_review_evidence를 실제 검수 결과로 작성한다.

```powershell
python scripts/production_kit.py art --book book.json --plan scene-plan.json --grid C:/work/generated-grid.png --inset 2 --out C:/work/batch-001-cells
```

좌표는 `(column*width//4, row*height//4)` 경계를 따른다. inset은 셀 테두리 제거용이며 얼굴이나 중요한 소품을 자르지 않도록 검수한다. EXIF 방향을 적용하고 RGB WebP로 저장한다. 셀마다 crop_box, pixel_size, SHA를 BATCH.json에 남기고 CONTACT.png를 만든다. 1280px 그리드의 한 셀은 약 320px이므로 고해상도 삽화라고 보고하지 않는다. 실제 읽기 폭에서 선명도를 확인하고 필요하면 더 큰 원본을 생성한다.

## 읽기 반영과 순차 배포

각 셀의 image 파일을 프로젝트 자산 폴더로 복사하고, 명시된 문단의 image/alt/scene_id를 설정한다. 새 출력 폴더에 reader를 생성해 본문·ID·어휘가 같고 그림이 대응 텍스트 앞에 있는지 확인한다. 기존 운영 사이트는 해당 figure와 자산만 수정하고 전체 초기 생성기로 덮어쓰지 않는다.

새 WebP와 수정 index 및 offline-manifest를 같은 커밋에 stage한다. 공개 HTML과 모든 신규 이미지의 SHA를 확인하고 다음 batch로 넘어간다. 실패한 배치의 원본/프롬프트/참조는 내부 기록에 보관하되 폐기 이미지를 웹에서 참조하지 않는다. 남은 수는 전체 장면표의 미승인 장면 수와 미배포 batch 수로 각각 계산한다. ‘파일 생성 수’만으로 장면 완성을 집계하지 않는다.

예제 synthetic-grid.png는 색상과 번호를 가진 합성 테스트 이미지다. 셀 순서 검증용이며 실제 생성 삽화의 미술적 품질·캐릭터 일관성을 증명하지 않는다.
