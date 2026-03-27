현재 전략을 평가합니다.

$ARGUMENTS: 추가 지시사항 (선택적)

다음을 수행하세요:

1. workspace/strategy.json 읽기
2. workspace/concerns/ 의 모든 concern 읽기
3. workspace/paper.json 읽기
4. 다음 기준으로 전략을 평가:
   - **coverage_score** (0-1): 모든 critical/major concern이 다뤄지는지
   - **persuasiveness_score** (0-1): 논증의 설득력
   - **feasibility_score** (0-1): 제안된 실험/증거의 실현 가능성
   - **gaps**: 누락되거나 약하게 다뤄진 concern 목록
   - **suggestions**: 구체적 개선 제안
   - **overall_assessment**: 종합 평가
5. 평가 결과를 workspace/strategy_eval.json에 저장
6. 점수와 주요 발견사항을 요약하여 보여주세요

추가 지시: $ARGUMENTS
