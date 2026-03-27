논문 PDF를 파싱하여 구조화합니다.

$ARGUMENTS 형식: <pdf_path>

다음을 수행하세요:

1. `python -m rebuttal.cli parse-paper-cmd $ARGUMENTS` 실행
2. 결과를 확인하고 파싱이 잘 되었는지 workspace/paper.json을 읽어 검증
3. 섹션이 제대로 분리되지 않았다면 수동으로 workspace/paper.json을 수정
