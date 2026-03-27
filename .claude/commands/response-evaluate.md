작성된 응답을 평가합니다.

$ARGUMENTS 형식: <reviewer_id> <concern_id> [추가 지시]
예: R1 W2 톤이 너무 방어적인지 체크

다음을 수행하세요:

1. workspace/responses/{reviewer_id}/{concern_id}.md 읽기 (현재 응답)
2. workspace/concerns/{reviewer_id}/{concern_id}.json 읽기 (원래 concern)
3. workspace/strategy.json 읽기 (전략 방향)
4. workspace/paper.json 읽기 (사실 확인용)

다음 기준으로 평가:
- **tone_score** (0-1): 전문적이고 건설적인 어조인지
- **persuasiveness_score** (0-1): 논증의 설득력
- **completeness_score** (0-1): concern의 핵심을 빠짐없이 다루는지
- **factual_accuracy_notes**: 논문과 불일치하거나 확인 필요한 부분
- **improvement_suggestions**: 구체적 개선 제안
- **overall_assessment**: 종합 평가

5. 평가 결과를 workspace/evaluations/{reviewer_id}/{concern_id}_eval.json에 저장
6. concern의 status를 "evaluated"로 업데이트
7. 점수와 핵심 피드백을 요약하여 보여주세요

추가 지시: $ARGUMENTS에서 reviewer_id, concern_id 이후 텍스트
