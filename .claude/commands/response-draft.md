특정 리뷰어의 특정 포인트에 대한 응답 초안을 작성합니다.

$ARGUMENTS 형식: <reviewer_id> <concern_id> [추가 지시]
예: R1 W2 novelty 관련 강하게 반박

다음을 수행하세요:

1. $ARGUMENTS에서 reviewer_id와 concern_id 파싱
2. workspace/concerns/{reviewer_id}/{concern_id}.json 읽기 (원래 concern)
3. workspace/strategy.json 읽기 (전략에서 이 concern의 테마 확인)
4. workspace/paper.json 읽기 (관련 섹션 참조)
5. workspace/references/patterns_merged.json이 있다면 읽어서 패턴 참조
6. workspace/experiments.json이 있다면 관련 실험 결과 참조

응답 작성 가이드:
- 전략의 tone_guidance를 따르세요
- concern의 원문을 먼저 인용(quote)
- 구체적 근거(논문 섹션, 수치, 실험 결과)를 들어 답변
- 레퍼런스 패턴이 있다면 구조/톤/논증 패턴을 참고
- 단순 방어가 아닌 건설적인 톤 유지

7. 작성한 응답을 workspace/responses/{reviewer_id}/{concern_id}.md에 저장
8. concern의 status를 "drafted"로 업데이트
9. 응답의 글자수를 보여주세요
