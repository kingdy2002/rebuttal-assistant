특정 리뷰어의 모든 포인트에 대해 응답 초안을 일괄 생성합니다.

$ARGUMENTS 형식: <reviewer_id> [추가 지시]
예: R1 전체적으로 정중한 톤, 실험 결과 적극 인용

다음을 수행하세요:

1. workspace/concerns/{reviewer_id}/ 디렉토리의 모든 concern 파일 읽기
2. workspace/strategy.json 읽기
3. workspace/paper.json 읽기
4. workspace/references/patterns_merged.json이 있다면 참조

5. 각 concern에 대해 순서대로 응답 초안 작성:
   - W1, W2, ... (weaknesses 먼저)
   - Q1, Q2, ... (questions 이후)
   - 각 응답을 workspace/responses/{reviewer_id}/{concern_id}.md에 저장
   - 각 concern status를 "drafted"로 업데이트

6. 전체 작성 결과 요약 (각 응답의 글자수, 총 글자수)

추가 지시: $ARGUMENTS에서 reviewer_id 이후 텍스트
