평가 결과를 반영하여 응답을 개선합니다.

$ARGUMENTS 형식: <reviewer_id> <concern_id> [추가 지시]
예: R1 W2 실험 결과를 더 구체적으로

다음을 수행하세요:

1. workspace/responses/{reviewer_id}/{concern_id}.md 읽기 (현재 응답)
2. workspace/evaluations/{reviewer_id}/{concern_id}_eval.json 읽기 (평가 결과)
3. workspace/debates/{reviewer_id}_{concern_id}_debate.json이 있다면 읽기 (토론 결과)
4. workspace/strategy.json 읽기
5. workspace/paper.json 읽기

개선 방향:
- 평가에서 지적된 improvement_suggestions 반영
- 토론 결과가 있다면 드러난 약점 보완
- 낮은 점수 항목 (tone, persuasiveness, completeness) 집중 개선
- 추가 지시 사항 반영

6. 개선된 응답을 workspace/responses/{reviewer_id}/{concern_id}.md에 덮어쓰기
7. concern의 status를 "improved"로 업데이트
8. 변경 사항을 요약하여 보여주세요

추가 지시: $ARGUMENTS에서 reviewer_id, concern_id 이후 텍스트
